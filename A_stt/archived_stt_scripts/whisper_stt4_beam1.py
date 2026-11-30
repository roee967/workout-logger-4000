from whisper_stt_common import run_variant


BASE_PROMPT = (
    "היום עשיתי אימון רגליים, התחלתי עם האק סקוואט ועברתי לנורדיק קרלס "
    "ולסינגל לג דדליפט, עם דגש על גלוטס והמסטרינג."
)


if __name__ == "__main__":
    run_variant("whisper_stt4_beam1", initial_prompt=BASE_PROMPT, beam_size=1)