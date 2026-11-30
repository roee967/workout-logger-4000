from whisper_stt_common import run_variant


BASE_PROMPT = (
    "חתירה יד אחת 20 קג 12 12 9"
    "כתף יד אחת על כבל 5 קג 10 10, סט אחרון 4 חזרות עם 5 קג ועוד 4 עם 3.75קג"
    "בנצ' פרס 55 קג סהכ על מוט 9 9"

)


if __name__ == "__main__":
    run_variant("whisper_stt5_no_vad", initial_prompt=BASE_PROMPT, vad_filter=False)