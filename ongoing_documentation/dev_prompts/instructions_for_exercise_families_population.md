# Instructions: Populate `exercise_families`

We are populating the existing PostgreSQL `exercise_families` table from the already-loaded exercise data.

Work strictly step by step. Keep the context focused on this task. Do not jump ahead, combine stages, or perform major database writes without my explicit approval.

## Operating Rules

- First inspect the existing schema, constraints, indexes, and current row counts.
- Identify the source table and columns that define canonical exercises. you do not need to connect to the sql server at this point, you can look at sql\schema_postgres_workout_logger.sql and staging\exercise_records_clean.json to find the schema and the actual exercises. Do not assume column names or relationships.
- Preserve all existing data. Do not delete, rewrite, or silently reclassify existing exercises or families.
- Use deterministic, explainable grouping rules. Do not rely on opaque bulk LLM classification.
- Treat ambiguous exercises as review candidates rather than forcing a family assignment.
- Keep a reproducible record of proposed mappings, rejected mappings, and unresolved exercises.
- Validate every stage before continuing.

## Stage 1: Inspect and Define the Target

Inspect:

- `exercise_families` schema, constraints, indexes, and current contents.
- The exercise source table and its relevant columns.
- Existing foreign keys and uniqueness rules.

Report the findings, assumptions, and any schema risks.

**Stop and wait for my explicit approval before generating candidates.**

## Stage 2: Generate Family Candidates

Create a proposed family catalog from the canonical exercises using transparent rules.

For every proposed family, show:

- Proposed family name.
- Member exercise IDs and canonical names.
- Reason for grouping.
- Confidence level: high, medium, or ambiguous.
- Exercises that could reasonably belong to multiple families.

a few examples: all types of situps should be under the same family. all types of pull up should be under "pullup" family, and so on

Do not write to PostgreSQL in this stage. Keep proposals separate from production tables.

**Stop and wait for my explicit approval of the candidate catalog.**

## Stage 3: Review and Resolve Ambiguities

Present only the ambiguous or low-confidence cases for my decision. Preserve my decisions as an explicit mapping or review artifact.

Do not infer approval from silence. Do not continue until I approve the resolved catalog.

**Stop and wait for my explicit approval before any database insert or update.**

## Stage 4: Populate the Database

After approval:

- Insert only approved families and approved exercise-to-family mappings.
- Use a transaction and conflict-safe behavior consistent with the existing schema.
- Do not modify unrelated tables.
- Do not overwrite existing mappings without showing the affected rows and receiving approval.
- Keep the operation rerunnable and idempotent.

Before execution, show the exact planned write summary:

- Number of new families.
- Number of new mappings.
- Number of existing rows that would be skipped.
- Number of conflicts or updates, if any.

**Stop and wait for my explicit approval immediately before executing the write.**

## Stage 5: Validate

After the approved write, validate:

- Final family and mapping row counts.
- Foreign-key integrity.
- Uniqueness and duplicate mappings.
- Exercises with no family.
- Families with no exercises.
- Any skipped, conflicting, or failed records.
- Idempotency by running the validation logic again without creating duplicates.

Report the results clearly and identify any remaining manual-review items.

Do not proceed to `ExerciseAliases`, workout logging, analytics, or unrelated schema work until this task is complete and I explicitly request it.
