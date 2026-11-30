# Initial STT Error Taxonomy

## Scope and method

This is an initial, manual analysis of the 17 transcripts in
`A_stt/transcripts/ground_truth_manual/after_manual`, paired only with
same-named files in `A_stt/transcripts/whisper_stt1_baseline`. Other files in
the STT directory are excluded. The source transcripts were not modified.

The corrected transcripts are treated as the editor's preferred versions, not
as independently verified ground truth. No audio was reviewed, so corrections
that reinterpret numbers, unclear speech or missing phrases remain provisional.
Frequency estimates below count recordings with at least one observed example
out of 17; categories overlap. The accompanying CSV records meaningful
correction events. Pure punctuation and formatting-only changes are omitted
unless they affect interpretation.

CSV severity is qualitative: **low** means primarily editorial or unambiguous
spelling normalization; **moderate** means a likely lexical or terminology
correction that could affect interpretation; **high** means a number, unit,
exercise structure or other workout fact may have changed.

## Categories

| Category | Observed frequency | Example | Impact | Best initial response |
|---|---:|---|---|---|
| Workout terminology and exercise-name recognition | 17/17 | `פיסטול` → `pistol`; `סופו סט` → `סופרסט`; `קופן אגן` → `copenhagen` | High when the exercise identity changes; otherwise moderate | Terminology dictionary for unambiguous canonical terms; few-shot examples for recurring phonetic confusions; prompt to preserve uncertain terms |
| Hebrew-English workout-term recognition and phonetic spelling | 17/17 | `הינג'ה פוך` → `hinge הפוך`; `השעשרת` → `השרשרת` | Moderate; can obscure the exercise, equipment or instruction | Domain-aware prompt and curated examples; dictionary for stable mappings |
| Numbers, sets, reps and durations | At least 10/17 | `חמש החזרות` → `15 חזרות`; `שלושה חזרות` → `13 חזרות` | Critical: errors can change recorded training data | Strict numerical-fidelity instruction; never infer or silently repair; flag uncertain numeric spans for review |
| Units, load allocation and equipment details | At least 4/17 | `18` → `18 כל יד`; `30 קילו על המות` → `30 קילו על המוט` | High, especially when weight-per-hand is confused with total load | Preserve explicit units and scope; prompt examples may help, but do not infer missing units |
| Missing, duplicated or mis-segmented words | At least 8/17 | `צד אחד` → `סט אחד`; `10,9,9` and a separate row sequence are reconstructed in `audio_24` | Moderate to critical, depending on whether a set or exercise is lost | Conservative prompt instructions; few-shot examples for common speech patterns; human review when reconstruction changes workout structure |
| Grammar, punctuation and readability | Present across the reviewed set | Sentence boundaries and punctuation are added to long run-on transcripts | Usually low, but punctuation can reverse meaning | Prompt may improve readability, but must preserve wording and avoid punctuation that asserts an uncertain interpretation |

## What the edits represent

- **Likely STT recognition errors:** phonetic renderings such as `הינג'ה פוך`
  corrected to `hinge הפוך`, or Hebrew words corrected to a plausible spoken
  term. These are still hypotheses until checked against audio.
- **Terminology normalization:** spelling or language choice changes such as
  `סופרסט`/`superset`, `קופן אגן`/`copenhagen`, and English exercise names.
  These improve consistency but are not necessarily recognition failures.
- **Editorial changes:** numerals are often converted from Hebrew words to
  digits, English capitalization/spelling is standardized, and punctuation or
  sentence boundaries are added. These should not be counted as accuracy gains
  unless the original meaning was actually misrecognized.
- **Potential meaning changes:** number reinterpretations, inferred missing
  workout structure, and punctuation that changes the reading need separate
  verification; they must not be accepted solely because they appear in the
  manually edited transcript.

## Corrections needing audio review

1. **`audio_20`:** `חמש החזרות` becomes `15 חזרות` for Spanish squat. This is a
   high-impact change from 5 to 15 reps; verify directly against the recording.
2. **`audio_27`:** `חמשה חזרות` becomes `15 חזרות` for calf raises. The manual
   version is plausible in context but changes the count substantially.
3. **`audio_12`:** `גלגל שלושה חזרות` becomes `גלגל 13 חזרות`. The intended count
   is unclear from text alone.
4. **`audio_28`:** `6.55 ו-4` becomes `6,5,5,4`. The decimal-like STT output may
   represent a rep sequence, but the four-count interpretation needs audio
   confirmation.
5. **`audio_24`:** the manual text assigns `10,9,9` to bench press and
   `10,10,10` to one-arm rows, while the STT text does not clearly separate
   those sequences. The added structure may be right but cannot be verified
   from the transcript pair alone.
6. **`audio_14`:** `לא נגמרתי באחרון` is changed to `לא, נגמרתי באחרון`. The
   punctuation changes the statement's meaning; listen before adopting either
   reading.
7. **`audio_26`:** the opening is reconstructed from garbled text into a
   coherent explanation about choosing a leg workout before football. This is
   plausible but includes substantial lexical reconstruction.
8. **`audio_5`:** sequences such as `11.97` and `10.07` are interpreted as
   `11,9,7` and `10,7`. The workout context supports rep counts, but the audio
   should decide.

## Implications for Layer B

Start with conservative correction, bilingual workout terminology, and an
explicit instruction to preserve every number, unit and workout detail. Keep
terminology normalization separate from factual correction. Build few-shot
examples only from reviewed, high-confidence corrections; exclude uncertain
numeric or structurally reconstructed examples until audio verification.
Benchmark numerical fidelity and exercise-name accuracy separately from
readability so stylistic cleanup cannot hide meaning regressions.
