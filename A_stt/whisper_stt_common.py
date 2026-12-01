import argparse
import json
import os
import site
import threading
from pathlib import Path
from typing import Any, Callable


SCRIPT_DIR = Path(__file__).resolve().parent
AUDIO_DIR = SCRIPT_DIR / "audio_clips" / "hebrew"
DEFAULT_CONFIG_FILE = SCRIPT_DIR / "run_config.json"
DLL_DIRECTORY_HANDLES = []
BASE_PROMPT = (
    "אימון כוח: מתח, חתירה יד אחת, האק סקוואט, לג קרל, סינגל לג, דדליפט, "
    "בנצ' פרס, שכיבות סמיכה, כפיפות בטן, סופרסט, מולטיסט, סטים, חזרות, קילו."
)


def _configure_nvidia_dll_paths():
    for site_packages in site.getsitepackages():
        for relative_path in ("nvidia/cublas/bin", "nvidia/cudnn/bin"):
            dll_dir = os.path.join(site_packages, *relative_path.split("/"))
            if not os.path.isdir(dll_dir):
                continue

            os.environ["PATH"] = dll_dir + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                DLL_DIRECTORY_HANDLES.append(os.add_dll_directory(dll_dir))


def _load_transcription_settings(path: Path) -> dict[str, Any]:
    try:
        settings = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError as error:
        raise ValueError(f"Whisper config file not found: {path}") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid JSON in Whisper config {path}: {error}") from error
    except OSError as error:
        raise ValueError(f"Could not read Whisper config {path}: {error}") from error
    if not isinstance(settings, dict):
        raise ValueError("Whisper config must contain a JSON object.")

    allowed_keys = {
        "model",
        "device",
        "compute_type",
        "language",
        "initial_prompt",
        "beam_size",
        "vad_filter",
        "condition_on_previous_text",
    }
    unknown_keys = set(settings) - allowed_keys
    if unknown_keys:
        raise ValueError(f"Unknown Whisper config keys: {', '.join(sorted(unknown_keys))}")
    defaults: dict[str, Any] = {
        "model": "large-v3",
        "device": "cuda",
        "compute_type": "float16",
        "language": "he",
        "initial_prompt": BASE_PROMPT,
        "beam_size": 5,
        "vad_filter": True,
        "condition_on_previous_text": False,
    }
    defaults.update(settings)
    for key in ("model", "device", "compute_type", "language"):
        if not isinstance(defaults[key], str) or not defaults[key].strip():
            raise ValueError(f"Whisper config '{key}' must be a non-empty string.")
    if defaults["initial_prompt"] is not None and not isinstance(
        defaults["initial_prompt"], str
    ):
        raise ValueError("Whisper config 'initial_prompt' must be a string or null.")
    if (
        isinstance(defaults["beam_size"], bool)
        or not isinstance(defaults["beam_size"], int)
        or defaults["beam_size"] < 1
    ):
        raise ValueError("Whisper config 'beam_size' must be a positive integer.")
    for key in ("vad_filter", "condition_on_previous_text"):
        if not isinstance(defaults[key], bool):
            raise ValueError(f"Whisper config '{key}' must be true or false.")
    return defaults


def create_transcriber(
    *,
    initial_prompt: str | None = None,
    beam_size: int | None = None,
    vad_filter: bool | None = None,
    config_file: Path | None = None,
) -> Callable[[Path], str]:
    """Create a thread-safe, lazily initialized Whisper transcriber."""
    settings = _load_transcription_settings(config_file or DEFAULT_CONFIG_FILE)
    active_prompt = (
        settings["initial_prompt"] if initial_prompt is None else initial_prompt
    )
    active_beam_size = settings["beam_size"] if beam_size is None else beam_size
    active_vad_filter = settings["vad_filter"] if vad_filter is None else vad_filter
    model = None
    model_lock = threading.Lock()

    def transcribe(audio_path: Path) -> str:
        nonlocal model
        with model_lock:
            if model is None:
                if settings["device"] == "cuda":
                    _configure_nvidia_dll_paths()
                from faster_whisper import WhisperModel

                model = WhisperModel(
                    settings["model"],
                    device=settings["device"],
                    compute_type=settings["compute_type"],
                )
            segments, _ = model.transcribe(
                str(audio_path),
                language=settings["language"],
                initial_prompt=active_prompt,
                vad_filter=active_vad_filter,
                beam_size=active_beam_size,
                condition_on_previous_text=settings["condition_on_previous_text"],
            )
            return " ".join(segment.text.strip() for segment in segments)

    return transcribe


def run_variant(
    variant_name,
    *,
    initial_prompt,
    beam_size=None,
    vad_filter=None,
):
    parser = argparse.ArgumentParser(description=f"Run {variant_name} on Hebrew workout recordings.")
    parser.add_argument(
        "audio",
        nargs="*",
        type=Path,
        help="Audio files to transcribe. If omitted, process all .ogg files in audio_clips/hebrew.",
    )
    parser.add_argument(
        "--output-root",
        type=Path,
        default=SCRIPT_DIR / "transcripts",
        help="Directory where this variant's transcripts are saved.",
    )
    args = parser.parse_args()

    audio_paths = args.audio or sorted(AUDIO_DIR.glob("*.ogg"))
    if not audio_paths:
        parser.error(f"No audio files found. Expected .ogg files in {AUDIO_DIR} or pass file paths.")

    missing_paths = [path for path in audio_paths if not path.is_file()]
    if missing_paths:
        parser.error("Audio file(s) not found: " + ", ".join(str(path) for path in missing_paths))

    transcribe = create_transcriber(
        initial_prompt=initial_prompt,
        beam_size=beam_size,
        vad_filter=vad_filter,
    )
    output_dir = args.output_root / variant_name
    output_dir.mkdir(parents=True, exist_ok=True)

    for audio_path in audio_paths:
        transcript = transcribe(audio_path)
        output_path = output_dir / f"{audio_path.stem}.txt"
        output_path.write_text(transcript, encoding="utf-8")
        print(f"[{variant_name}] {audio_path.name}\n{transcript}\nSaved: {output_path}\n")