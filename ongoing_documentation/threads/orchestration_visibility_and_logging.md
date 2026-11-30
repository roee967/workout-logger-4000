# Project Direction: Story-Driven Workout Logger AI

## 1. Vision & Core Concept
The goal of this project is to build an application that lets users log workouts by simply telling a story. Instead of filling out rigid forms, users will provide highly conversational, natural, and non-linear inputs (e.g., describing sets, reps, weight drops due to fatigue, or cardio distances all mixed with casual commentary). 

Our engineering task is to reliably interpret this natural narrative, extract the critical fitness metrics, and structure them cleanly into our existing PostgreSQL database schema.

---

## 2. Infrastructure Philosophy (Pure Self-Hosting)
This entire project runs strictly on **local home server hardware**. 
* **Data Privacy:** All workout data, user stories, and application telemetry must remain entirely within our local network. No logging payloads should leave the server.
* **Resource Optimization:** We avoid resource bloat. Rather than introducing new database flavors just for analytics, our infrastructure tools must link directly into our **existing running PostgreSQL server instance** (using a separate, dedicated database/schema like `langfuse_db`).

---

## 3. Core Technical Stack
* **Language & Orchestration:** Python, utilizing **LangGraph** to manage the conversational flows and multi-step reasoning required to parse complex stories.
* **Storage:** Our existing PostgreSQL instance for workout records, application data, and internal telemetry tables.
* **Observability Platform:** **Langfuse** (Self-hosted Open-Source Edition via Docker), chosen for its zero-cost scaling model, native LangGraph ecosystem tracking, and low resource overhead.

---

## 4. Visual-First Engineering Workflow
Because language models are non-deterministic, visual tools are our primary method for making architectural decisions, designing state logic, and catching edge cases. We rely heavily on two visual feedback loops:

### A. Design-Time Visualization (Planning the AI's Brain)
* We choose tools that let us look at the code composition visually. We will actively compile our LangGraph structures into visual flowcharts (via native Mermaid.js rendering or local workspace extensions) to ensure our orchestration maps match our mental models before we write heavy logic.

### B. Runtime Trace Diagrams (Tracking the AI's Decisions)
* When a user submits a story, we need to see exactly *how* the AI processed it. We rely on visual tracing tools (specifically the Langfuse Graph Trace View) to map live runtime executions as hierarchical charts. 
* This allows us to instantly spot where a model misinterpreted text, what data payload passed between processing steps, token usage, and precisely which node triggered an error or took a wrong conditional turn.

---

## 5. Development Strategy for the Ide Chatbot
When we build out the code repository, keep these guiding rules in mind:
1. Prioritize clean, modular Python orchestration that plays nicely with automated telemetry decorators or callback systems.
2. Ensure infrastructure configurations (like Docker Compose setups) seamlessly bridge new services directly to our existing database credentials without disrupting the active schema hardware.
3. Keep the pipeline highly observable; design code paths so that state inputs and outputs are crystal clear when rendered on a telemetry canvas.

## 6. Development Lifecycle & Changelog Protocol

### A. Human-in-the-Loop Safeguards
* **Architectural Versioning:** Tie every major code evolution, state design shift, or prompt modification to a clear version number to allow instant rollbacks. also in terms of folder organization, dont just save files in the general folder, save it in an organized way so it can be found easily based on the file's purpose and context.
* **Validation Checkpoints:** Halt generation at critical orchestration junctions. No complex multi-step reasoning or routing paths may be deployed until I visually review and approve the blueprint.
* **High-Fidelity Context:** Every code generation or structural update must include brief documentation explaining *what* is changing, *why*, how data flows to PostgreSQL, and how node-to-node handovers operate.

### B. Automated Changelog Maintenance
* **File Requirement:** Create and continuously maintain a `changelog.md` file in the root directory as our primary synchronization anchor.
* **Pre-Generation Rule:** Log a concise entry *before* writing or updating code files whenever an architectural layout, prompt, or database interaction changes.
* **Mandatory Entry Fields:** 
  * Iteration version number (e.g., `[v0.1.0]`).
  * Current status (e.g., `Active`, `Awaiting Review`, `Approved`).
  * Technical summary of *what* is changing.
  * Technical reasoning of *why* the change is necessary.
  * Explicit human validation criteria (e.g., "Review generated Mermaid diagram at `docs/graph.png`").
