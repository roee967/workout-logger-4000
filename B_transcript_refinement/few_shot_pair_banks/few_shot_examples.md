# Few-Shot Refinement Examples

These 20 short examples are taken from the 17 same-name STT/manual pairs in
`A_stt/transcripts/whisper_stt1_baseline` and
`A_stt/transcripts/ground_truth_manual/after_manual`. Each input and corrected
snippet is copied from its source transcript; examples are not generated or
rewritten. The manually corrected text is the target wording, but has not been
independently checked against audio.

Examples involving uncertain number reinterpretations or reconstructed workout
structure were excluded. Source recording IDs are included so future
benchmarking can keep few-shot source recordings out of held-out evaluation.

## Examples

### FS-001 — Exercise-name normalization

Source: `audio_3` · Relevance: high

Demonstrates recognizing a phonetic Hebrew rendering of an English exercise
name while preserving rep counts.

**Input:** `פייק, פושאפ, 8, 8, 7`

**Corrected:** `pike pushup 8, 8, 7`

### FS-002 — Exercise-name normalization

Source: `audio_3` · Relevance: medium

Standardizes the English exercise spelling without changing the counts.

**Input:** `סייד, סיט-אפ, 12, 12, 12`

**Corrected:** `side sit-up, 12, 12, 12`

### FS-003 — Exercise name and number formatting

Source: `audio_4` · Relevance: high

Recovers the exercise name and formats the same spoken rep sequence as
numerals.

**Input:** `גוד מורינגס, עשרים, חמש עשרה, שתים עשרה`

**Corrected:** `good mornings, 20,15,12`

### FS-004 — Phonetic word recognition

Source: `audio_5` · Relevance: medium

Corrects a likely phonetic error in an exercise description and leaves the
stated load unchanged.

**Input:** `כתפיים מרחקות עם משקולת מאולתרת של חמש קילו`

**Corrected:** `כתפיים הרחקות עם משקולת מאולתרת של חמש קילו`

### FS-005 — Bilingual workout terminology

Source: `audio_10` · Relevance: high

Normalizes the exercise name across Hebrew and English while preserving
equipment and numbers.

**Input:** `בבנצ' פרס, שקולות יד, 22 קילו, 10 חזרות`

**Corrected:** `בBench press, משקולות יד, 22 קילו, 10 חזרות`

### FS-006 — Phonetic phrase recognition

Source: `audio_10` · Relevance: medium

Uses local exercise context to correct a garbled Hebrew phrase without adding
details.

**Input:** `שקיבה לגב, חזה פרפר`

**Corrected:** `שכיבה על הגב, חזה פרפר`

### FS-007 — Bilingual workout terminology

Source: `audio_10` · Relevance: high

Keeps the Hebrew sentence and code-switching while standardizing two workout
terms.

**Input:** `מחזיק קטלבל ואז עושה סווינג מצד לצד דרך האמצע`

**Corrected:** `מחזיק kettlebell ואז עושה swing מצד לצד דרך האמצע`

### FS-008 — Anatomical term recognition

Source: `audio_12` · Relevance: high

Corrects a phonetic recognition error in the Hebrew name for hip adductors.

**Input:** `מקרבי ערך`

**Corrected:** `מקרבי ירך`

### FS-009 — Exercise-name normalization

Source: `audio_12` · Relevance: high

Standardizes a phonetic English exercise name without expanding the transcript.

**Input:** `סינגל לג דדליפט`

**Corrected:** `single leg deadlift`

### FS-010 — Exercise name and code-switching

Source: `audio_12` · Relevance: high

Normalizes the exercise name and preserves the exact duration.

**Input:** `הולו בדי ל-35 שניות`

**Corrected:** `hollow body ל-35 שניות`

### FS-011 — Exercise and equipment terminology

Source: `audio_14` · Relevance: high

Recovers exercise and equipment terms in a Hebrew-English sentence while
retaining the load.

**Input:** `פייספול חברים שתי חבלים לקבל, קבל משם שבע וחצי קילו`

**Corrected:** `facepull מחברים שתי חבלים לקבל, cable machine שבע וחצי קילו`

### FS-012 — Exercise-name normalization

Source: `audio_20` · Relevance: medium

Uses the canonical English exercise spelling and leaves the Hebrew description
intact.

**Input:** `וול סיט עם רגל אחת`

**Corrected:** `wall-sit עם רגל אחת`

### FS-013 — Exercise and muscle terminology

Source: `audio_20` · Relevance: high

Normalizes exercise and muscle terminology while preserving the speaker's
mixed-language phrasing.

**Input:** `לג קרל בשביל ההמסטרינג`

**Corrected:** `leg curl בשביל ה hamstring`

### FS-014 — Exercise-name normalization

Source: `audio_20` · Relevance: medium

Standardizes a phonetic exercise name and retains the original Hebrew wording.

**Input:** `ספאניש סקווט עם גומיה`

**Corrected:** `spanish squat עם גומיה`

### FS-015 — Exercise-name recognition

Source: `audio_22` · Relevance: high

Recognizes a phonetic rendering of a common exercise name from workout context.

**Input:** `להק סקוט`

**Corrected:** `hack squat`

### FS-016 — Technical term and code-switching

Source: `audio_23` · Relevance: medium

Corrects a phonetic technical term while preserving the surrounding Hebrew
phrase.

**Input:** `הינג'ה פוך`

**Corrected:** `hinge הפוך`

### FS-017 — Phonetic word recognition

Source: `audio_23` · Relevance: medium

Uses sentence meaning to fix a one-word recognition error without rewriting
the statement.

**Input:** `כי זה מעריך את האימון`

**Corrected:** `כי זה מאריך את האימון`

### FS-018 — Bilingual workout terminology

Source: `audio_25` · Relevance: medium

Uses the user's Hebrew rendering specifically for lunges and preserves the
load allocation.

**Input:** `lunging עם 16 קילו כל יד`

**Corrected:** `לאנג'ים עם 16 קילו כל יד`

### FS-019 — Anatomical term and code-switching

Source: `audio_26` · Relevance: high

Normalizes a phonetic anatomical term while retaining the speaker's sentence
structure.

**Input:** `תרגיל להיפ פלקסורס`

**Corrected:** `תרגיל ל hip flexors`

### FS-020 — Exercise name and phonetic word recognition

Source: `audio_27` · Relevance: high

Standardizes a repeated exercise name, corrects a nearby word, and preserves
the five-second hold.

**Input:** `נורדיק נורדיק עם מחזקה של חמש שניות כל חזרה`

**Corrected:** `nordic, nordic עם החזקה של 5 שניות כל חזרה`
