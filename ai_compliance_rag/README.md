# AI Compliance RAG System

## Overview

This project is a Retrieval-Augmented Generation (RAG) system for automated compliance checking of insurance plans against regulatory rules. It supports document ingestion, chunking, embedding, automated rule-based checks, issue extraction, rulecard management, and audit logging, with results exportable for further review or integration.

---

## Project Flow

1. **Ingest Documents**
   - Use scripts to ingest and index plan and regulation PDFs into structured JSON files.
   - Example scripts:
     - `scripts/ingest_plan.py` — Ingests and indexes plan PDFs.
     - `scripts/ingest_regulation.py` — Ingests and indexes regulation PDFs.
   - Output: Indexed JSON files in `data/plans/` and `data/reg_index.json`.

2. **Chunking & Embedding**
   - Documents are split into chunks and embedded using Sentence Transformers.
   - This enables semantic search and retrieval for compliance checking.

3. **Run Compliance Checks**
   - Use `scripts/auto_checks.py` to compare plan(s) against rules and regulations.
   - Inputs:
     - Plan index directory (`data/plans/`)
     - Regulation index (`data/reg_index.json`)
     - Rules file (`data/rules.json`)
   - Output: Results in `data/results/` (one JSON per run).

4. **Review Results**
   - Results include summary (Pass/Fail/NeedsReview) and detailed explanations.
   - Review "NeedsReview" and "Fail" items for manual follow-up.

5. **Export Issues**
   - Use `scripts/export_issues.py` to extract issues from results for tracking or ticketing.
   - Use `scripts/create_issues_from_results.py` to generate issue files from results.

6. **Rulecard Management**
   - Use `scripts/propose_rulecards.py` to propose new rulecards based on results or evidence.
   - Rulecards help formalize and manage compliance rules.

7. **Push Tickets**
   - Use `scripts/push_tickets.py` to push generated issues/tickets to external systems or outbox.

8. **Audit Logging & Review**
   - All compliance check runs and major actions are logged in `data/audit/audit_log.jsonl`.
   - Use `core/audit.py` and related modules for audit and review processes.

---

## API Endpoints (Example)

To expose the core functionality via REST API (e.g., using FastAPI for Swagger/OpenAPI support):

### 1. Ingest Plan

```python
POST /api/ingest/plan
Body: { "pdf_path": "data/plan.pdf" }
Response: { "status": "success", "plan_index_path": "data/plans/plan1.json" }
```

### 2. Ingest Regulation

```python
POST /api/ingest/regulation
Body: { "pdf_path": "data/regulation.pdf" }
Response: { "status": "success", "reg_index_path": "data/reg_index.json" }
```

### 3. Run Compliance Check

```python
POST /api/check
Body: {
  "plan_index_path": "data/plans/plan1.json",
  "reg_index_path": "data/reg_index.json",
  "rules_path": "data/rules.json"
}
Response: { "status": "success", "results_path": "data/results/<run_id>.json" }
```

### 4. Get Results

```python
GET /api/results/{run_id}
Response: { ...results JSON... }
```

### 5. Export Issues

```python
POST /api/issues/export
Body: { "results_path": "data/results/<run_id>.json" }
Response: { "status": "success", "issues_path": "data/issues/issues.json" }
```

### 6. Propose Rulecards

```python
POST /api/rulecards/propose
Body: { "results_path": "data/results/<run_id>.json" }
Response: { "status": "success", "rulecards_path": "data/rulecards.json" }
```

### 7. Push Tickets

```python
POST /api/tickets/push
Body: { "issues_path": "data/issues/issues.json" }
Response: { "status": "success", "outbox_path": "data/tickets_outbox/<ticket_id>.json" }
```

> **Tip:** Use FastAPI to auto-generate Swagger UI for interactive testing. Example:
> ```bash
> uvicorn app:app --reload
> ```
> Then visit `http://localhost:8000/docs` for Swagger UI.

---

## Instructions: Running Auto Check After Rule Update

Whenever you update the rules (edit `data/rules.json`):

1. **Re-run the compliance check** to apply the new rules:
   ```bash
   $env:PYTHONPATH="ai_compliance_rag/src"; python ai_compliance_rag/scripts/auto_checks.py --plans-dir ai_compliance_rag/data/plans --reg-index ai_compliance_rag/data/reg_index.json --rules ai_compliance_rag/data/rules.json
   ```
   - On Windows PowerShell, use `$env:PYTHONPATH=...; python ...`
   - On Linux/macOS, use `PYTHONPATH=ai_compliance_rag/src python ...`

2. **Check the output** in `ai_compliance_rag/data/results/` for new results files.

3. **Review the results** for any new compliance issues or items needing manual review.

---

## Automating Auto Checks on File Changes

To automatically trigger compliance checks when rules, plans, or regulations are updated, you can use one of the following approaches:

### 1. Local File Watcher (Python Example)

Install [watchdog](https://pypi.org/project/watchdog/):

```bash
pip install watchdog
```

Create a script like `watch_and_run.py`:

```python
import subprocess
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import time

WATCHED_PATHS = [
    "ai_compliance_rag/data/rules.json",
    "ai_compliance_rag/data/plans/",
    "ai_compliance_rag/data/reg_index.json"
]

class ChangeHandler(FileSystemEventHandler):
    def on_modified(self, event):
        if any(event.src_path.endswith(path) for path in WATCHED_PATHS):
            print(f"Detected change in {event.src_path}, running auto_checks.py...")
            subprocess.run([
                "python", "ai_compliance_rag/scripts/auto_checks.py",
                "--plans-dir", "ai_compliance_rag/data/plans",
                "--reg-index", "ai_compliance_rag/data/reg_index.json",
                "--rules", "ai_compliance_rag/data/rules.json"
            ])

if __name__ == "__main__":
    event_handler = ChangeHandler()
    observer = Observer()
    for path in WATCHED_PATHS:
        observer.schedule(event_handler, path=path, recursive=True)
    observer.start()
    print("Watching for changes...")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
```

Run this watcher in the background to automatically trigger checks on file changes.

### 2. CI/CD Integration

- Set up a GitHub Actions workflow or similar CI/CD pipeline to run auto_checks.py whenever relevant files are pushed or merged.

### 3. API Trigger

- Add an endpoint (e.g., `/api/trigger-check`) to your FastAPI app that runs the compliance check when called (e.g., after a file upload or rule update).

---

## Database Integration

By default, this project uses JSON files for storing plans, regulations, results, issues, and audit logs. **Direct database integration is not included out of the box**, but the codebase is modular and can be adapted for database use.

### How to Connect to a Database

- **Replace File I/O with Database Operations:**  
  Refactor scripts and modules to read/write from your database (e.g., PostgreSQL, MySQL, MongoDB, SQLite) instead of JSON files.
- **Use an ORM or Database Driver:**  
  - For SQL databases, use [SQLAlchemy](https://www.sqlalchemy.org/) or [Tortoise ORM](https://tortoise-orm.readthedocs.io/).
  - For MongoDB, use [PyMongo](https://pymongo.readthedocs.io/).
- **API Layer:**  
  If you build a REST API (e.g., with FastAPI), connect your endpoints to the database for CRUD operations.
- **Migration Example:**  
  - Change `json.load(open(...))` to a database query (e.g., `session.query(Plan).all()`).
  - Change `json.dump(..., open(...))` to a database insert/update.

### Example: Using SQLAlchemy in FastAPI

```python
from sqlalchemy.orm import Session
from .models import Plan, Regulation, Result

def get_plan(db: Session, plan_id: int):
    return db.query(Plan).filter(Plan.id == plan_id).first()
```

### Migration Steps

1. Design your database schema (tables/collections for plans, regulations, results, issues, etc.).
2. Implement models and CRUD logic.
3. Refactor scripts and/or API endpoints to use the database instead of files.
4. Update documentation and tests.

**Note:**  
- You can migrate incrementally (e.g., start with results or issues).
- For large-scale or production use, a database is recommended for scalability and concurrency.

---

## Notes

- Ensure all dependencies are installed (see `pyproject.toml`).
- For embedding, the system uses `sentence-transformers` and may download models from HuggingFace Hub.
- For API development, FastAPI is recommended for easy Swagger/OpenAPI integration.
- Audit logs are stored in `data/audit/audit_log.jsonl` for traceability and review.

---

## Example Swagger/OpenAPI Integration

If you use FastAPI, endpoints defined as above will automatically appear in Swagger UI at `/docs`. You can test all endpoints interactively.

---

## Troubleshooting

- If you encounter import errors, ensure `PYTHONPATH` includes `ai_compliance_rag/src`.
- If you update rules or documents, always re-run the compliance check to refresh results.
- For advanced rule management, use the rulecard proposal and ticket pushing scripts.

---
