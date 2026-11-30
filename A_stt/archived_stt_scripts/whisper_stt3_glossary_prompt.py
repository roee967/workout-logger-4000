from whisper_stt_common import run_variant


EXERCISE_GLOSSARY = (
    "מונחי אימון: מתח, חתירה יד אחת, מלאך קיר, האק סקוואט, לג קרל, "
    "סינגל לג דדליפט, בנץ' פרס, כסא רומי, כתף לטרלית, שכיבות שמיכה, "
    "מקרבי ירך, גלגל בטן, סופרסט, סינגל סט; hack squat, leg curl, "
    "single-leg deadlift, bench press, lat raise."
)


if __name__ == "__main__":
    run_variant("whisper_stt3_glossary_prompt", initial_prompt=EXERCISE_GLOSSARY)