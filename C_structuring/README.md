# Layer C — Semantic Structuring

Layer C takes a refined natural-language transcript from Layer B and extracts
one structured workout session. It sends a single request to OpenRouter,
constrains the response to the Pydantic `WorkoutSession` schema, validates the
result, and saves a traceable run.

Layer C does not refine the transcript, write to the database, or replace
human review. Its validated JSON is the handoff for Layer D.

## Main components

- [`run.py`](run.py): command-line runner for a single structuring request.
- [`pydantic_schemas.py`](pydantic_schemas.py): output data model.
- [`sys_prompts/`](sys_prompts): semantic extraction instructions.
- [`run_config.json`](run_config.json): editable default model, prompt, and
  generation settings; command-line options can override these defaults.
- `runs/`: timestamped request results and manifests.

For setup, command examples, option details, and run-file descriptions, see
the [Layer C usage manual](usage.md).
