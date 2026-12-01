
from whisper_stt_common import BASE_PROMPT, run_variant


if __name__ == "__main__":
    run_variant("whisper_stt1_baseline", initial_prompt=BASE_PROMPT)
