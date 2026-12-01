"""Telegram interface for workout transcription and human review."""

from __future__ import annotations

import asyncio
import logging
import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

from dotenv import load_dotenv
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.error import TelegramError
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

from A_stt.whisper_stt_common import create_transcriber
from C_structuring.pydantic_schemas import WorkoutSession
from D_streaming_data import loader
from R0_bot_router.router import (
    ConversationMemory,
    load_router_config,
    route_message,
)
from orchestration.patch import patch_workout
from orchestration.pipeline import PipelineStageError, process_audio, process_text

PROJECT_ROOT = Path(__file__).resolve().parent
MAX_TELEGRAM_TEXT_LENGTH = 4000
APPROVE_CALLBACK_PREFIX = "approve:"
logger = logging.getLogger(__name__)
transcribe_audio = create_transcriber()


def _is_authorized(update: Update, context: ContextTypes.DEFAULT_TYPE) -> bool:
    user = update.effective_user
    return (
        user is not None
        and user.id == context.application.bot_data["allowed_user_id"]
    )


def _format_workout(session: WorkoutSession) -> str:
    def value_or_missing(value: object) -> str:
        return "—" if value is None else str(value)

    lines = [
        "Workout draft — reply with corrections or tap Record workout.",
        f"Date: {value_or_missing(session.session_date)}",
        f"Name: {session.session_name}",
        f"Place: {value_or_missing(session.session_place)}",
        f"Template: {value_or_missing(session.session_template)}",
    ]
    if session.session_notes:
        lines.append(f"Session notes: {session.session_notes}")

    lines.append("Exercises:")
    for exercise_position, exercise in enumerate(session.exercises, start=1):
        lines.append(f"{exercise_position}. {exercise.exercise_name}")
        lines.append(f"   Original: {exercise.verbatim_raw_text}")
        for set_position, workout_set in enumerate(exercise.sets, start=1):
            reps = value_or_missing(workout_set.rep_count)
            duration = value_or_missing(workout_set.duration_seconds)
            weight = (
                "—"
                if workout_set.weight_kg is None
                else f"{workout_set.weight_kg:g} kg"
            )
            lines.append(
                f"   Set {set_position}: {reps} reps; {duration} sec; {weight}"
            )
        if exercise.notes:
            lines.append(f"   Notes: {exercise.notes}")
    return "\n".join(lines)


def _approval_keyboard(draft_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton(
                    "Approve workout",
                    callback_data=f"{APPROVE_CALLBACK_PREFIX}{draft_id}",
                )
            ]
        ]
    )


def _format_error(operation: str, error: Exception) -> str:
    explanations = {
        "stt": "Audio transcription failed; the recording was not processed.",
        "refinement": "Transcript refinement failed; the workout was not processed.",
        "structuring": "Workout structuring failed; no draft was created.",
        "patch": "The correction could not be applied; the saved draft is unchanged.",
        "patch_publish": (
            "The correction was saved, but Telegram could not display the updated draft."
        ),
        "publish_draft": (
            "The workout draft was saved, but Telegram could not display it completely."
        ),
        "commit": "The workout could not be recorded; the draft remains available.",
        "start_run": "The recording could not be registered for processing.",
        "finish_run": "The draft was created, but the processing run could not be finalized.",
        "router": "I could not understand or route that message.",
        "text_pipeline": "The text workout could not be processed.",
        "router_lookup": "I could not check which draft this reply refers to.",
        "audio_download": "I could not download the voice message.",
        "audio_pipeline": "The workout recording could not be processed.",
    }
    explanation = explanations.get(
        operation,
        f"The {operation.replace('_', ' ')} operation failed.",
    )
    details = str(error).strip() or type(error).__name__
    if len(details) > 500:
        details = details[:497] + "..."
    return f"{explanation}\nDetails: {details}"


async def _record_error(
    *,
    operation: str,
    error: Exception,
    run_id: str | None = None,
    draft_id: str | None = None,
) -> None:
    try:
        await asyncio.to_thread(
            loader.record_pipeline_error,
            run_id=run_id,
            draft_id=draft_id,
            operation=operation,
            error_type=type(error).__name__,
            error_msg=str(error) or type(error).__name__,
        )
    except Exception:
        logger.exception("Could not write %s failure to PostgreSQL", operation)

    if draft_id is not None:
        try:
            await asyncio.to_thread(
                loader.record_pending_error,
                draft_id,
                type(error).__name__,
                str(error) or type(error).__name__,
            )
        except Exception:
            logger.exception("Could not attach %s failure to its draft", operation)


async def _send_error(
    *,
    message: Any,
    operation: str,
    error: Exception,
    run_id: str | None = None,
    draft_id: str | None = None,
    status_message: Any | None = None,
    already_logged: bool = False,
) -> None:
    if not already_logged:
        logger.exception(
            "Telegram operation %s failed",
            operation,
            exc_info=(type(error), error, error.__traceback__),
        )
        await _record_error(
            operation=operation,
            error=error,
            run_id=run_id,
            draft_id=draft_id,
        )
    response_text = _format_error(operation, error)
    if status_message is not None:
        try:
            await status_message.edit_text(response_text)
            return
        except Exception:
            logger.exception("Could not edit processing message with error")
    try:
        await message.reply_text(response_text)
    except Exception:
        logger.exception("Could not send Telegram error reply for %s", operation)


async def _publish_draft(
    *,
    context: ContextTypes.DEFAULT_TYPE,
    draft: dict[str, Any],
    session: WorkoutSession,
    message: Any,
) -> Any:
    draft_id = str(draft["draft_id"])
    text = _format_workout(session)
    full_json = session.model_dump_json(ensure_ascii=False, indent=2)
    needs_attachment = len(text) > MAX_TELEGRAM_TEXT_LENGTH
    if needs_attachment:
        text = (
            f"Workout draft: {session.session_name}\n"
            "The complete structured draft is attached as JSON. "
            "Reply to this message with corrections or tap Record workout."
        )

    keyboard = _approval_keyboard(draft_id)
    try:
        await message.edit_text(text, reply_markup=keyboard)
        published_message = message
    except TelegramError:
        logger.exception("Could not edit the existing workout summary message")
        published_message = await context.bot.send_message(
            chat_id=draft["telegram_chat_id"],
            text=text,
            reply_markup=keyboard,
        )
        await asyncio.to_thread(
            loader.update_summary_message_id,
            draft_id,
            published_message.message_id,
        )

    if needs_attachment:
        document = BytesIO(full_json.encode("utf-8"))
        document.name = f"workout-{draft_id}.json"
        await context.bot.send_document(
            chat_id=draft["telegram_chat_id"],
            document=document,
            reply_to_message_id=published_message.message_id,
        )
    return published_message


async def _present_pipeline_result(
    *,
    context: ContextTypes.DEFAULT_TYPE,
    message: Any,
    status_message: Any,
    result: Any,
) -> None:
    try:
        if result.draft_json is None:
            raise RuntimeError("The pipeline completed without producing a workout draft.")
        session = WorkoutSession.model_validate_json(result.draft_json)
        draft = await asyncio.to_thread(loader.get_pending_workout, result.draft_id)
    except Exception as error:
        await _send_error(
            message=message,
            operation="publish_draft",
            error=error,
            run_id=result.run_id,
            draft_id=result.draft_id,
            status_message=status_message,
        )
        return

    try:
        await _publish_draft(
            context=context,
            draft=draft,
            session=session,
            message=status_message,
        )
    except Exception as error:
        await _send_error(
            message=message,
            operation="publish_draft",
            error=error,
            run_id=result.run_id,
            draft_id=result.draft_id,
        )


def _router_reply_text(decision: Any) -> str:
    if decision.intent == "analysis_request":
        return (
            "Workout-history analysis is not available yet. You can send a "
            "voice recording or text workout log for me to record."
        )
    return decision.reply.strip()


async def start_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    message = update.effective_message
    if message is None:
        return
    if not _is_authorized(update, context):
        await message.reply_text("This bot is configured for its owner only.")
        return
    await message.reply_text(
        "Send a voice recording, audio file, or text workout log. You can also "
        "chat with me. I will return a workout draft; reply to it with a "
        "correction or tap Record workout."
    )


async def handle_audio(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None:
        return
    if not _is_authorized(update, context):
        await message.reply_text("This bot is configured for its owner only.")
        return
    if chat.type != "private":
        await message.reply_text("Please send recordings in a private chat with me.")
        return

    media = message.voice or message.audio
    if media is None:
        await message.reply_text("Please send an audio recording or voice message.")
        return

    status_message = None
    operation = "audio_download"
    result = None
    try:
        status_message = await message.reply_text("Listening to your voice message…")
        telegram_file = await context.bot.get_file(media.file_id)
        suffix = Path(getattr(media, "file_name", None) or "recording.ogg").suffix
        with TemporaryDirectory(prefix="workout-audio-") as directory:
            audio_path = Path(directory) / f"recording{suffix or '.ogg'}"
            await telegram_file.download_to_drive(custom_path=str(audio_path))
            operation = "stt"
            transcript = await asyncio.to_thread(transcribe_audio, audio_path)
            if not transcript.strip():
                raise ValueError("Speech transcription returned an empty transcript.")

            operation = "router"
            memory: ConversationMemory = context.application.bot_data[
                "conversation_memory"
            ]
            decision = await asyncio.to_thread(
                route_message,
                transcript,
                input_kind="voice_transcript",
                history=memory.get(chat.id),
            )
            if decision.intent in {"workout_recording", "workout_text"}:
                await status_message.edit_text("Processing your workout recording…")
                operation = "audio_pipeline"
                result = await asyncio.to_thread(
                    process_audio,
                    audio_path,
                    transcribe=lambda _audio_path: transcript,
                    telegram_chat_id=chat.id,
                    telegram_msg_id=message.message_id,
                    bot_summary_msg_id=status_message.message_id,
                    reference_datetime=message.date,
                )
                memory.remember(
                    chat.id,
                    transcript,
                    "Your workout draft is ready. Review it, approve it, or reply "
                    "to the draft with a correction.",
                )
            else:
                reply_text = _router_reply_text(decision)
                if not reply_text:
                    raise RuntimeError("The router returned an empty reply.")
                await status_message.edit_text(reply_text)
                memory.remember(chat.id, transcript, reply_text)
    except PipelineStageError as error:
        result = error.result
        operation = result.failed_operation or "audio_pipeline"
        await _send_error(
            message=message,
            operation=operation,
            error=error,
            run_id=result.run_id,
            draft_id=result.draft_id,
            status_message=status_message,
            already_logged=True,
        )
        return
    except Exception as error:
        await _send_error(
            message=message,
            operation=operation,
            error=error,
            status_message=status_message,
        )
        return

    if result is None:
        return
    await _present_pipeline_result(
        context=context,
        message=message,
        status_message=status_message,
        result=result,
    )


async def _handle_text_message(
    *,
    context: ContextTypes.DEFAULT_TYPE,
    message: Any,
    chat_id: int,
) -> None:
    memory: ConversationMemory = context.application.bot_data["conversation_memory"]
    status_message = None
    try:
        decision = await asyncio.to_thread(
            route_message,
            message.text,
            history=memory.get(chat_id),
        )
        if decision.intent in {"workout_text", "workout_recording"}:
            status_message = await message.reply_text(
                "Structuring your text workout…"
            )
            result = await asyncio.to_thread(
                process_text,
                message.text,
                telegram_chat_id=chat_id,
                telegram_msg_id=message.message_id,
                bot_summary_msg_id=status_message.message_id,
                reference_datetime=message.date,
            )
            assistant_text = (
                "Your workout draft is ready. Review it, approve it, or reply "
                "to the draft with a correction."
            )
            memory.remember(chat_id, message.text, assistant_text)
        else:
            reply_text = _router_reply_text(decision)
            if not reply_text:
                raise RuntimeError("The router returned an empty reply.")
            await message.reply_text(reply_text)
            memory.remember(chat_id, message.text, reply_text)
            return
    except PipelineStageError as error:
        result = error.result
        await _send_error(
            message=message,
            operation=result.failed_operation or "text_pipeline",
            error=error,
            run_id=result.run_id,
            draft_id=result.draft_id,
            status_message=status_message,
            already_logged=True,
        )
        return
    except Exception as error:
        await _send_error(
            message=message,
            operation="router",
            error=error,
        )
        return

    await _present_pipeline_result(
        context=context,
        message=message,
        status_message=status_message,
        result=result,
    )


async def handle_correction(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    message = update.effective_message
    chat = update.effective_chat
    if message is None or chat is None or not message.text:
        return
    if not _is_authorized(update, context):
        await message.reply_text("This bot is configured for its owner only.")
        return
    if chat.type != "private":
        await message.reply_text("Please send messages in a private chat with me.")
        return

    draft: dict[str, Any] | None = None
    if message.reply_to_message is not None:
        try:
            draft = await asyncio.to_thread(
                loader.get_pending_workout_for_telegram,
                chat.id,
                message.reply_to_message.message_id,
            )
        except LookupError:
            draft = None
        except Exception as error:
            await _send_error(
                message=message,
                operation="router_lookup",
                error=error,
            )
            return
    if draft is None:
        await _handle_text_message(
            context=context,
            message=message,
            chat_id=chat.id,
        )
        return

    correction_saved = False
    try:
        if draft["status"] != "pending":
            raise ValueError(
                f"This workout is {draft['status']} and cannot be corrected."
            )
        current_draft = draft["draft_json"]
        correction = await asyncio.to_thread(
            patch_workout,
            current_draft,
            message.text,
        )
        await asyncio.to_thread(
            loader.record_correction,
            str(draft["draft_id"]),
            message.text,
            correction,
            expected_draft=current_draft,
        )
        correction_saved = True
        await message.reply_text("Correction applied. The updated draft is below.")
        await _publish_draft(
            context=context,
            draft=draft,
            session=correction,
            message=message.reply_to_message,
        )
    except Exception as error:
        draft_id = str(draft["draft_id"]) if draft is not None else None
        run_id = str(draft["run_id"]) if draft is not None else None
        await _send_error(
            message=message,
            operation="patch_publish" if correction_saved else "patch",
            error=error,
            run_id=run_id,
            draft_id=draft_id,
        )


async def handle_approval(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    query = update.callback_query
    if query is None:
        return
    try:
        await query.answer()
    except TelegramError:
        logger.exception("Could not acknowledge workout approval callback")
    if not _is_authorized(update, context):
        await query.edit_message_text("This bot is configured for its owner only.")
        return
    if query.message is None or not query.data:
        return

    draft_id = query.data.removeprefix(APPROVE_CALLBACK_PREFIX)
    draft: dict[str, Any] | None = None
    try:
        draft = await asyncio.to_thread(loader.get_pending_workout, draft_id)
        if (
            draft["telegram_chat_id"] != query.message.chat_id
            or draft["bot_summary_msg_id"] != query.message.message_id
        ):
            raise ValueError("This approval button is not linked to this workout draft.")
        if draft["status"] not in {"pending", "committed"}:
            raise ValueError(f"This workout is {draft['status']} and cannot be recorded.")
        workout_id = await asyncio.to_thread(loader.commit_draft, draft_id)
    except Exception as error:
        await _send_error(
            message=query.message,
            operation="commit",
            error=error,
            run_id=str(draft["run_id"]) if draft is not None else None,
            draft_id=draft_id,
        )
        return

    try:
        await query.edit_message_text(
            f"Workout recorded successfully (ID: {workout_id})."
        )
    except Exception as error:
        logger.exception("Workout was recorded but Telegram confirmation failed")
        await _record_error(
            operation="approval_notification",
            error=error,
            run_id=str(draft["run_id"]),
            draft_id=draft_id,
        )
        try:
            await query.message.reply_text(
                f"Workout recorded successfully (ID: {workout_id}), "
                "but I could not update the original message."
            )
        except Exception:
            logger.exception("Could not send workout commit confirmation")


async def handle_telegram_error(
    _update: object,
    context: ContextTypes.DEFAULT_TYPE,
) -> None:
    if context.error is not None:
        logger.error(
            "Unhandled Telegram update error for update %s",
            getattr(_update, "update_id", None),
            exc_info=(
                type(context.error),
                context.error,
                context.error.__traceback__,
            ),
        )


def build_application(
    *,
    token: str,
    allowed_user_id: int,
) -> Application:
    application = Application.builder().token(token).build()
    application.bot_data["allowed_user_id"] = allowed_user_id
    router_config = load_router_config()
    application.bot_data["conversation_memory"] = ConversationMemory(
        max_messages=router_config["history_messages"]
    )
    application.add_handler(CommandHandler("start", start_command))
    application.add_handler(CallbackQueryHandler(handle_approval, pattern=r"^approve:"))
    application.add_handler(
        MessageHandler(filters.VOICE | filters.AUDIO, handle_audio)
    )
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_correction)
    )
    application.add_error_handler(handle_telegram_error)
    return application


def main() -> None:
    load_dotenv(PROJECT_ROOT / ".env", override=False)
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    allowed_user_id = os.getenv("TELEGRAM_ALLOWED_USER_ID")
    if not token:
        raise RuntimeError("Set TELEGRAM_BOT_TOKEN in the environment or project .env.")
    if not allowed_user_id:
        raise RuntimeError(
            "Set TELEGRAM_ALLOWED_USER_ID to your Telegram numeric user ID."
        )
    try:
        owner_id = int(allowed_user_id)
    except ValueError as error:
        raise ValueError("TELEGRAM_ALLOWED_USER_ID must be an integer.") from error

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    build_application(token=token, allowed_user_id=owner_id).run_polling()


if __name__ == "__main__":
    main()
