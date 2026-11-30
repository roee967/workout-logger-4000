# Terminology Ambiguities

This note explains why some dictionary entries are unresolved or marked
`contextual_only` / `review_required`. The examples come only from the 17
same-name STT/manual pairs. The manual wording is useful evidence of
preference, but it has not been independently checked against audio.

The corresponding term IDs, aliases, source recordings and statuses are in
`terminology_dictionary.csv` and `terminology_dictionary.json`.

## Preferred forms that vary

### Bench press — EX-001

The manual uses both `Bench press` and `bench press`. The exercise name itself
is clear, but capitalization is not consistent. The full `בנצ' פרס` phrase
supports the mapping; a shorter `בנצ'` can refer to the exercise or the bench
equipment. In `בבנצ' פרס`, the Hebrew prefix ב must remain in the refined
sentence.

### Face pull — EX-009

The manual writes both `face pull` and `facepull`; the STT also produces
phonetic forms such as `פייסבול` and `פייספול`. The exercise identity is
plausible, but the preferred spacing has not been decided.

### Shoulder and lateral raises — EX-011

The examples include `shoulder raise`, `הרמת כתף לטרליות`,
`הרמות כתף לטרליות`, `הרמת כתף צידית` and `כתף לטרלית`. These may refer to
related movements, but the transcript evidence does not justify collapsing
them into one canonical exercise label. Preserve the speaker's more specific
wording.

### Wall sit — EX-019

Both `wall sit` and `wall-sit` appear. More importantly, one-leg, two-leg and
raised-heel versions are distinct descriptions. A spelling cleanup must not
remove those qualifiers.

### Leg curl — EX-020

In the same manually corrected recording, the exercise is written first as
`leg curl` and later as `לג קרל`. This is evidence of code-switching, not a
settled preference for one spelling.

### Plank — EX-026

The manual uses both `פלנק` and `פלאנק`. No preferred Hebrew spelling is
established by these examples.

### Dumbbells and Roman-chair station — EQ-003, EQ-004

The manual alternates between `משקולות יד`, `דאמבלים` and `דמבלים`. It also
uses both `כיסא רומי` and `ספסל רומי` for the Roman-chair station. Retain the
speaker's wording until a preferred form is chosen; do not assume every generic
`משקולת` means dumbbells.

### Code-switched muscle names — MG-005, MG-010

One manual transcript uses both `quads` and `הארבע ראשי` in the same thought.
The biceps references likewise use both `bicep` and `יד קדמית`. The STT form
`הקוד` is only interpretable as `quads` from context. Preserve the intended
code-switch instead of globally translating or replacing these terms.

### Set terminology — TM-001, TM-002, TM-003

The manual uses `סופרסט` and `סופר סט`, `סינגל סט` and `סט אחד`, and
`מולטיסט` and `מולטי סט`. These spelling/wording variants should not lead the
refiner to infer set structure. In particular, `סט משולש` is not established
as a synonym for `מולטי סט`, and the word `סופרסט` does not identify which
exercises are paired if the surrounding transcript is unclear.

### Total-load wording — QN-007

The manual uses `טוטאל`, while STT uses `טוטל`. This is a plausible spelling
correction, but the term does not authorize calculating a total or changing
whether a stated weight is per hand, per side or total.

## Context-dependent mappings

- **Pull-ups (EX-002):** `מתח משקל` specifies a weighted variation. Do not
  reduce it to unqualified `מתח`.
- **Cable machine (EQ-002):** `קבל משם` is supported as `cable machine` only
  where the sentence is explicitly about that equipment.
- **Hip adductors vs. abductors (MG-001, MG-002):** `מקרבי ירך` and
  `מרחיקי ירך` are distinct. A phrase containing both is not an alias for
  either one alone.
- **Olympic bar (EQ-005):** the full `מוט אולימפי` is specific; a bare `מוט`
  is generic and should not be expanded.
- **Sets, reps and scope (QN-001–QN-006):** preserve all counts and the
  difference between `כל יד`, `כל רגל` and `כל צד`. These terms are not
  interchangeable.

## Provisional recognition examples

These are useful reminders for future prompt work, not safe deterministic
mappings:

- In `audio_10`, the STT's `רוטיישנר` is manually corrected to `rotational`
  near a kettlebell movement. It appears once, and the audio has not been
  checked; keep the dictionary entry low-confidence.
- In `audio_13`, `הקוד` is corrected to `quads` while the speaker also says
  `הארבע ראשי`. The bilingual context makes the correction plausible, but a
  global `הקוד` → `quads` replacement would be unsafe.
- In `audio_23`, `הינג'ה פוך` is corrected to `hinge הפוך` in a description
  of a lower-back machine. Use this only when that context is present.

## Important non-dictionary ambiguities

Some difficult transcript corrections are not terminology aliases and must
not be encoded as substitutions:

- `audio_20`: `חמש החזרות` becomes `15 חזרות`.
- `audio_27`: `חמשה חזרות` becomes `15 חזרות`.
- `audio_12`: `שלושה חזרות` becomes `13 חזרות`.
- `audio_28`: `6.55 ו-4` becomes `6,5,5,4`.
- `audio_24`: the manual assigns rep sequences to bench press and one-arm rows
  that are not clearly separated in the STT.
- `audio_14`: punctuation changes `לא נגמרתי באחרון` to `לא, נגמרתי באחרון`,
  which changes the reading.

These examples need audio or user confirmation before becoming trusted
few-shot examples, terminology aliases or benchmark truth. The dictionary must
never guess numbers, units, workout structure or intended meaning.
