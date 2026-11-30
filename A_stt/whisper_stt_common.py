import argparse
import os
import site
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
AUDIO_DIR = SCRIPT_DIR / "audio_clips" / "hebrew"
DLL_DIRECTORY_HANDLES = []


def _configure_nvidia_dll_paths():
    for site_packages in site.getsitepackages():
        for relative_path in ("nvidia/cublas/bin", "nvidia/cudnn/bin"):
            dll_dir = os.path.join(site_packages, *relative_path.split("/"))
            if not os.path.isdir(dll_dir):
                continue

            os.environ["PATH"] = dll_dir + os.pathsep + os.environ.get("PATH", "")
            if hasattr(os, "add_dll_directory"):
                DLL_DIRECTORY_HANDLES.append(os.add_dll_directory(dll_dir))


def run_variant(
    variant_name,
    *,
    initial_prompt,
    beam_size=5,
    vad_filter=True,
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

    _configure_nvidia_dll_paths()

    from faster_whisper import WhisperModel

    model = WhisperModel("large-v3", device="cuda", compute_type="float16")
    output_dir = args.output_root / variant_name
    output_dir.mkdir(parents=True, exist_ok=True)

    for audio_path in audio_paths:
        segments, _ = model.transcribe(
            str(audio_path),
            language="he",
            initial_prompt=initial_prompt,
            vad_filter=vad_filter,
            beam_size=beam_size,
            condition_on_previous_text=False,
        )
        transcript = " ".join(segment.text.strip() for segment in segments)
        output_path = output_dir / f"{audio_path.stem}.txt"
        output_path.write_text(transcript, encoding="utf-8")
        print(f"[{variant_name}] {audio_path.name}\n{transcript}\nSaved: {output_path}\n")