import os
import sys
from pathlib import Path

import assemblyai as aai


def main() -> None:
    if "ASSEMBLYAI_API_KEY" not in os.environ:
        raise RuntimeError("Set ASSEMBLYAI_API_KEY in your environment.")

    audio = Path(sys.argv[1] if len(sys.argv) > 1 else "workout.mp3")
    if not audio.exists():
        raise FileNotFoundError(audio)

    config = aai.TranscriptionConfig(
        speech_models=["universal-3-5-pro"],
        prompt=(
            "A user describes a gym workout in Hebrew and English, switching languages within a sentence."
            "The recording documents a performed workout, so it is essential to get the numbers "
            "(sets, reps, weights, duration, etc.) and exercises right"
            "the recording will also describe muscles, anatomy, movement mechanics, training volume, load, technique, etc."
        ),
        keyterms_prompt=[
            "bench press",
            "single leg",
            "range of motion",
            "eccentric",
            "concentric",
            "isometric",
            "scapular retraction",
            "hip hinge",
            "posterior chain",
            "latissimus dorsi",
            "quadriceps",
            "hamstrings",
            "gluteus maximus",
            "RPE",
            "repetitions in reserve",
        ],
    )

    transcript = aai.Transcriber(
        api_key=os.environ["ASSEMBLYAI_API_KEY"]
    ).transcribe(audio, config=config, poll_timeout=600)

    if transcript.status == aai.TranscriptStatus.error:
        raise RuntimeError(f"Transcription failed: {transcript.error}")

    print(transcript.text)
    with open(r"C:\Users\roeed\Desktop\RD\AI_JOURNEY\workout_logger\stt_testing\trans1.txt", "w", encoding="utf-8") as file:
        file.write(transcript.text)


if __name__ == "__main__":
    main()