# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project state

A small FastAPI CRUD API for course enrollments, backed by a CSV file instead of a database. There is no test suite, linter config or README yet.

- `enrollment.py` is the whole application: the `app` object, the route handlers, and the CSV helper functions they call.
- `main.py` is still the PyCharm "Hi, PyCharm" template and is not part of the app.
- `requirements.txt` lists `fastapi`, `uvicorn` and `requests` with no versions. `requests` is not used yet.

Update this file when tests, lint tooling or more modules are added.

## Commands

Development is on Windows. PyCharm generated the project, and its `.idea/` folder isn't tracked.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt

uvicorn enrollment:app --reload
```

Interactive API docs are at http://127.0.0.1:8000/docs once the server is running.

## Architecture

The requirements spec (rules, endpoints, status codes) is "Activity 1: Course Enrollment Management". `enrollment.py` is organised in four layers, top to bottom:

- **Request validation** (`validate_body` / `validate_field`) is plain Python; Pydantic models are deliberately not used. Bodies arrive as `dict`. Every field problem (missing, unknown, null, wrong type, bad email, course or status) is collected into a single 422 whose `detail` lists all of them. POST accepts `CREATE_FIELDS` (no `status`, because new rows are always `Active`). PUT requires all of `EDITABLE_FIELDS`. PATCH accepts any subset of them. `fee_paid` must be a real JSON integer (`type(v) is int`, so `true`, floats and strings are rejected).
- **CSV storage** (`load_rows`/`save_rows`): `enrollment_id` and `fee_paid` are converted to `int` when read. Writes always use the fixed `FIELDNAMES` order and go through a temp file plus `os.replace`. The CSV path is `enrollments.csv` next to the module, or `$ENROLLMENTS_CSV` if that's set.
- **Business rules** (`check_business_rules`, `ensure_email_unique`) raise `HTTPException`s: 400 for fee/Completed/Cancelled rule violations and 409 for a duplicate email (case-insensitive). PUT and PATCH both build the record *as it would be saved* and validate that. This is how a PATCH that changes `course` gets its fee checked against the new course.
- **Endpoints** are sync `def`s, because file I/O blocks. Every read-modify-write runs under `_csv_lock`. New IDs are `max(existing) + 1`, starting at 101.

`data/enrollments.csv` holds the three clean seed rows from the spec. The app never reads it.

## Testing

There's no test suite in the repo. To test end to end without touching the real data, point a second server at a copy of the seed data:

```powershell
$env:ENROLLMENTS_CSV = "$env:TEMP\enrollments.csv"; Copy-Item data\enrollments.csv $env:ENROLLMENTS_CSV
uvicorn enrollment:app --port 8011
```
