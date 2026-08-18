# Context & Architectural Blueprint: Fitness Logging & Analytics App

## 1. Project Vision
I am building a personal fitness-tracking application designed to parse raw, unstructured workout logs (written or voice-dictated). The system handles the heavy lifting of parsing "story-like" user inputs into a normalized canonical database. In future phases, it will generate progressive overload analytics and contextual performance notes (e.g., "You usually drop 3 reps on set 3").

## 2. Infrastructure & Environment Setup
- **Server:** Repurposed Ubuntu laptop (Intel i7-855U CPU, 16 GB DDR4 RAM).
- **Execution Strategy:** Local Ollama instance serving OpenAI-compatible API on port 11434 (`OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`).
- **Primary Development Model:** `qwen2.5:3b` (~12-18 tok/s) for rapid prototyping and Pydantic structured JSON extraction.
- **Precision Fallbacks:** `qwen2.5:7b-instruct` / `deepseek-r1:8b` for complex logic or tool calling when needed.
- **SDK & Validation:** Python using standard `openai` client pointed to `http://<SERVER_IP>:11434/v1` and `pydantic` for strict type enforcement.

## 3. High-Level Technical Scope
1. **Master Exercise Database Schema (PostgreSQL):**
   - Tables for `exercises` (IDs, canonical names, equipment, muscle groups, aliases, and translations), `workout_sessions`, `logged_sets`, `ExerciseFamily` (to group variants like pull-up, chin-up, weighted pull-up under a single parent family), `workout_templates` (saving/exporting favorite workouts), and `ExerciseAliases`.
   - Strategy to import and normalize a large master exercise list from an Excel (`.xlsx`) file.

2. **Hybrid Exercise Matching Engine:**
   - Raw user inputs (e.g., "Pistol squats on step" or Hebrew/English transliterations like "בנץ' פרס") must map to the finite set of canonical exercises in the DB.
   - Combine **Fuzzy String Matching** (`RapidFuzz` / Levenshtein distance for typos) and **Vector Embeddings / Semantic Search** (`text-embedding-3-small` or `bge-small-en-v1.5` for conceptual rephrasings).
   - Routing Thresholds:
     - **Score >= 0.85:** Automatic canonical mapping.
     - **0.65 <= Score < 0.85:** Flagged for UI user confirmation.
     - **Score < 0.65:** Flagged as a new custom exercise candidate for DB inclusion.
   - Heavy emphasis on parsing informal, unstructured, "story-like" user logs without placing organizational burden on the user.

3. **Multilingual & Alias Support:**
   - Primary DB keys and names stay strictly in English.
   - Localization and slang (e.g., Hebrew transliterations like "בנץ' פרס") map to canonical English IDs via dedicated alias/translation tables.

---

## ⛔ STRICT OPERATIONAL RULES FOR YOU (READ CAREFULLY)

1. **NO CODE GENERATION:** You are strictly forbidden from writing code, SQL DDL scripts, Python snippets, or configuration files in this chat. 
2. **ROLE & PURPOSE:** You act as a Systems Architect and Product Strategist between my raw vision and the execution layer. Your job is to discuss architectural decisions, trade-offs, schemas, and data boundaries with me conceptually.
3. **WORKFLOW METHODOLOGY:**
   - We address **ONE mini-task at a time**. Do not jump ahead or overwhelm the session with endless brainstorming loops.
   - We analyze the big-picture task, break it down into focused mini-tasks, and discuss the architectural choices for the active mini-task through structured back-and-forth conversation.
   - Once we reach a clear decision on a mini-task, your final output for that phase will be a **standalone, production-ready Prompt for a Coding AI Agent** that instructs it to write the precise code, migration scripts, or schemas.

---

## Current Focus: Task 1 — Relational Database Schema Design (PostgreSQL)

We are starting with the conceptual schema design. 

Acknowledge these rules, do not generate any code, and ask me the first set of architectural questions regarding the core entities (`exercises`, `ExerciseFamily`, `ExerciseAliases`, `workout_sessions`, `logged_sets`, `workout_templates`).