"""Classify Telegram text and generate safe conversational replies."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Literal, Sequence

from config import config
from openai import APIError, OpenAI
from pydantic import BaseModel, ConfigDict, ValidationError

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG_FILE = Path(__file__).with_name("run_config.json")
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
InputKind = Literal["text", "voice_transcript"]


class RouterError(Exception):
    """The router could not prepare or validate a response."""


class RouteDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")

    intent: Literal[
        "workout_text",
        "workout_recording",
        "conversation",
        "analysis_request",
        "clarification",
    ]
    reply: str


class ConversationMemory:
    """Small in-memory chat history; history is reset when the bot restarts."""

    def __init__(self, max_messages: int = 8) -> None:
        if max_messages < 0:
            raise ValueError("max_messages must be zero or greater.")
        self._max_messages = max_messages
        self._messages: dict[int, list[dict[str, str]]] = {}
        self._lock = threading.Lock()

    def get(self, chat_id: int) -> list[dict[str, str]]:
        with self._lock:
            return [message.copy() for message in self._messages.get(chat_id, [])]

    def remember(self, chat_id: int, user_text: str, assistant_text: str) -> None:
        with self._lock:
            messages = self._messages.setdefault(chat_id, [])
            messages.extend(
                [
                    {"role": "user", "content": user_text},
                    {"role": "assistant", "content": assistant_text},
                ]
            )
            if self._max_messages == 0:
                messages.clear()
            else:
                del messages[:-self._max_messages]


def load_router_config(path: Path = DEFAULT_CONFIG_FILE) -> dict[str, Any]:
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise RouterError(f"Router config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise RouterError(f"Invalid JSON in router config {path}: {error}") from error
    except OSError as error:
        raise RouterError(f"Could not read router config {path}: {error}") from error
    if not isinstance(settings, dict):
        raise RouterError("Router config must contain a JSON object.")

    allowed_keys = {
        "model",
        "system_prompt_file",
        "temperature",
        "top_p",
        "max_tokens",
        "history_messages",
    }
    unknown_keys = set(settings) - allowed_keys
    if unknown_keys:
        raise RouterError(f"Unknown router config keys: {', '.join(sorted(unknown_keys))}")
    model = settings.get("model", config.OPENROUTER_MODELS.GPT_4o_mini.value)
    prompt_file = settings.get(
        "system_prompt_file",
        "R0_bot_router/system_prompt.md",
    )
    temperature = settings.get("temperature", 0.2)
    top_p = settings.get("top_p")
    max_tokens = settings.get("max_tokens", 400)
    history_messages = settings.get("history_messages", 8)
    if not isinstance(model, str) or not model.strip():
        raise RouterError("Router config 'model' must be a non-empty string.")
    if not isinstance(prompt_file, str) or not prompt_file.strip():
        raise RouterError("Router config 'system_prompt_file' must be a path.")
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)):
        raise RouterError("Router config 'temperature' must be a number.")
    if not 0 <= temperature <= 2:
        raise RouterError("Router config 'temperature' must be between 0 and 2.")
    if top_p is not None and (
        isinstance(top_p, bool) or not isinstance(top_p, (int, float))
    ):
        raise RouterError("Router config 'top_p' must be a number or null.")
    if top_p is not None and not 0 < top_p <= 1:
        raise RouterError("Router config 'top_p' must be greater than 0 and at most 1.")
    if isinstance(max_tokens, bool) or not isinstance(max_tokens, int) or max_tokens < 1:
        raise RouterError("Router config 'max_tokens' must be a positive integer.")
    if (
        isinstance(history_messages, bool)
        or not isinstance(history_messages, int)
        or history_messages < 0
    ):
        raise RouterError("Router config 'history_messages' must be zero or greater.")

    prompt_path = Path(prompt_file)
    if not prompt_path.is_absolute():
        prompt_path = PROJECT_ROOT / prompt_path
    try:
        system_prompt = prompt_path.read_text(encoding="utf-8-sig")
    except OSError as error:
        raise RouterError(f"Could not read router system prompt {prompt_path}: {error}") from error
    if not system_prompt.strip():
        raise RouterError(f"Router system prompt is empty: {prompt_path}")
    return {
        "model": model,
        "system_prompt_file": prompt_path,
        "system_prompt": system_prompt,
        "temperature": float(temperature),
        "top_p": float(top_p) if top_p is not None else None,
        "max_tokens": max_tokens,
        "history_messages": history_messages,
    }


def route_message(
    text: str,
    *,
    input_kind: InputKind = "text",
    history: Sequence[dict[str, str]] = (),
    client: OpenAI | None = None,
    config_file: Path | None = None,
) -> RouteDecision:
    if not text.strip():
        raise ValueError("Router input must not be empty.")
    if not config.OPENROUTER_API_KEY and client is None:
        raise RouterError(
            "OPEN_ROUTER_API_KEY is missing. Add it to the project .env file "
            "or environment."
        )
    settings = load_router_config(config_file or DEFAULT_CONFIG_FILE)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": settings["system_prompt"]}
    ]
    messages.extend(
        message
        for message in history
        if message.get("role") in {"user", "assistant"}
        and isinstance(message.get("content"), str)
    )
    input_description = (
        "transcribed voice recording"
        if input_kind == "voice_transcript"
        else "typed text message"
    )
    messages.append(
        {
            "role": "user",
            "content": (
                f"Input kind: {input_description}\n"
                "Classify and respond to this content:\n"
                f"{text}"
            ),
        }
    )
    request: dict[str, Any] = {
        "model": settings["model"],
        "messages": messages,
        "temperature": settings["temperature"],
        "max_tokens": settings["max_tokens"],
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "RouteDecision",
                "strict": True,
                "schema": RouteDecision.model_json_schema(),
            },
        },
    }
    if settings["top_p"] is not None:
        request["top_p"] = settings["top_p"]
    active_client = client or OpenAI(
        base_url=OPENROUTER_BASE_URL,
        api_key=config.OPENROUTER_API_KEY,
    )
    try:
        response = active_client.chat.completions.create(**request)
    except APIError as error:
        raise RouterError(f"Router model request failed: {error}") from error
    if not response.choices:
        raise RouterError("Router model returned no response.")
    raw_response = response.choices[0].message.content
    if not isinstance(raw_response, str) or not raw_response.strip():
        raise RouterError("Router model returned no structured decision.")
    try:
        return RouteDecision.model_validate_json(raw_response)
    except ValidationError as error:
        raise RouterError(f"Router response did not match its schema: {error}") from error
