# Context & Architectural Blueprint: Fitness Logging & Analytics App

## 1. Project Vision
I am building a personal fitness-tracking application designed to parse raw workout logs (written or voice-dictated), normalize the data into a canonical database. in the future it would generate progressive overload analytics and contextual performance notes (e.g., "You usually drop 3 reps on set 3").

## 2. Infrastructure & Environment Setup
- **Server:** Repurposed Ubuntu laptop (Intel i7-855U CPU, 16 GB DDR4 RAM).
- **Execution Strategy:** Local Ollama instance serving OpenAI-compatible API on port 11434 (`OLLAMA_NUM_PARALLEL=1`, `OLLAMA_MAX_LOADED_MODELS=1`).
- **Primary Development Model:** `qwen2.5:3b` (~12-18 tok/s) for rapid prototyping and Pydantic structured JSON extraction.
- **Precision Fallbacks:** `qwen2.5:7b-instruct` / `deepseek-r1:8b` for complex logic or tool calling when needed.
- **SDK & Validation:** Python using standard `openai` client pointed to `http://<SERVER_IP>:11434/v1` and `pydantic` for strict type enforcement.

## 3. Immediate Goal & Focus for This Session
We are starting by building the **Canonical Exercise Bank & Matching Engine** along with the foundational **SQL Database Schema**. 

### Key Technical Requirements to Build:
1. **Master Exercise Database Schema (PostgreSQL):**
   - Need tables for `exercises` (ids, canonical names, equipment, muscle groups, aliases and translations), `workout_sessions`, and `logged_sets`, `ExerciseFamily` to capture variants of an exercise (pull up, chin up, one hand pullup all should be under pullup family), `workout_template` to save, import or export favourite sessions, `EexerciseAliases` table if needed
   - Need a strategy to import and normalize a large master exercise list from an Excel (`.xlsx`) file.

2. **Hybrid Exercise Matching Engine:**
   - Raw user inputs (e.g., "Pistol squats on step" or Hebrew/English transliterations like "בנץ' פרס") must be matched against the finite set of canonical exercises in the DB.
   - Combine **Fuzzy String Matching** (`RapidFuzz` / Levenshtein distance for typos) and **Vector Embeddings / Semantic Search** (`text-embedding-3-small` or `bge-small-en-v1.5` for rephrasings).
   - Scoring & Routing Thresholds:
     - **Score >= 0.85:** Automatic canonical mapping.
     - **0.65 <= Score < 0.85:** Flagged for UI user confirmation.
     - **Score < 0.65:** Flagged as a new custom exercise candidate to add to the DB.
   - emphasize on parsing Story-like input, putting the organization  burden on the system and not on the user 

3. **Multilingual & Alias Support:**
   - Primary DB identifiers must stay strictly in English.
   - Localization/aliases (e.g., Hebrew transliterations or slang) should map to canonical IDs via an alias/translation structure.

---

## your job and style:
you are not a developer bot. you are the layer between my vision and the actual build of dbs and codebase. you're job is to discuss these issues with me one by one until we reach a point we know what we choose to do, then you will write prompts for each minitask, so that a developer ai bot will actually write the scripts to build the dbs, and write the classes that will be the data structure of the project. i do not want to enter a loop of brainstorming, so we will do one minitask at a time.
### big task vs minitasks
we have  really big tasks and the coder bot won't tackle them at once. when we brainstorm we need to look at the big picture and then dive into how we divide it to minitasks, brainstorm each of the minitasks seperately, then you formulate the prompt for the coder bot. 
**in short**: your input is vision, we do back and forth, and then when we're ready your output is a prompt designed for a coder ai bot. 

## our big tasks in hand:
Please guide me step-by-step through:
1. Designing the relational SQL database schema (DDL statements) to hold canonical exercises, aliases, workouts, and sets.
2. Writing a Python script to import my master `.xlsx` exercise file into this database.
3. Building the Python `ExerciseMatcher` class implementing the hybrid fuzzy + vector matching logic with confidence score thresholds.


Let's begin with Step 1 (Database Schema Design).