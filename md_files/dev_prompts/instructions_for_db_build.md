# Instructions: Excel to Database ETL Pipeline

We are building a 3-stage ETL pipeline to migrate our Excel workout data into PostgreSQL. 

Execute this pipeline strictly step-by-step. Do NOT merge these steps into a single script. After completing each step, present the verification results and wait for my explicit approval before moving to the next stage.

---

### Stage 1: Extraction & Staging
* Read the Excel workbook and clean raw data (headers, nulls, date formats).
* Dump the structured data into intermediate JSON staging files.
* **Stop & Verify:** Show me record counts per sheet, sample JSON outputs, and any dropped rows. Wait for approval.

### Stage 2: Schema Validation & Audit
* Parse the JSON staging files through Pydantic domain models.
* Catch and log any validation errors without touching the database.
* **Stop & Verify:** Show me a summary table (total records vs. valid vs. invalid) and any field-level validation errors. Do not proceed until errors are resolved and approved.

### Stage 3: Database Streaming
* Ingest the validated records into PostgreSQL in proper relational order (parents first, then dependents).
* Use transactional batching with conflict handling (`ON CONFLICT`).
* **Stop & Verify:** Run direct `SELECT COUNT(*)` queries against PostgreSQL and display the final row counts for verification.