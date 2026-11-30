
from whisper_stt_common import run_variant


BASE_PROMPT = (
    "אימון כוח: מתח, חתירה יד אחת, האק סקוואט, לג קרל, סינגל לג, דדליפט, "
    "בנצ' פרס, שכיבות סמיכה, כפיפות בטן, סופרסט, מולטיסט, סטים, חזרות, קילו."
)


if __name__ == "__main__":
    run_variant("whisper_stt1_baseline", initial_prompt=BASE_PROMPT)
