# Workout Storytelling App — Processing Architecture

## 1. Project Overview

The application allows users to describe their workout sessions naturally, as if telling a story.

The system converts this unstructured speech into reliable, normalized and structured workout records that can be stored in SQLite or exported to Excel.

The processing pipeline consists of four distinct layers.

## 2. Overall Architecture

### Layer A — Speech-to-Text (STT)

**Input:** Original audio recording.

**Output:** Raw text transcript.

The application currently uses Whisper for transcription.

Recordings are typically 1–5 minutes long and may contain Hebrew, English, or mixed-language speech. Audio quality can range from quiet indoor recordings to noisy outdoor environments.

This layer is already implemented and functioning reasonably well.

### Layer B — Transcript Refinement

**Input:** Raw STT transcript.

**Output:** Corrected and normalized natural-language transcript.

Purpose:
- Correct STT recognition mistakes.
- Recognize workout-specific terminology.
- Normalize exercise names and technical vocabulary.
- Preserve natural Hebrew-English code-switching.
- Improve readability and punctuation.
- Preserve all original workout information without introducing new details.

This layer must remain separate from structured workout extraction.

It should not identify database entities, create sets or exercises as structured objects, or infer missing workout details.

### Layer C — Semantic Parsing

**Input:** Refined natural-language transcript.

**Output:** Structured workout data validated against a Pydantic schema.

The LLM interprets the workout narrative and extracts the relevant information into the application's established data model.

This layer is already substantially implemented.

### Layer D — Deterministic Persistence

**Input:** Validated structured JSON.

**Output:** Reliable database records.

A deterministic script handles validation, normalization required by the database, and insertion into SQLite or other storage formats.

This layer should not rely on an LLM.

It is already implemented.
