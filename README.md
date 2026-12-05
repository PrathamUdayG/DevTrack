# DevTrack

A minimal Django backend API for tracking engineering issues and reporters, built with an Object-Oriented domain model and JSON file persistence.

## Project Structure

```text
devtrack/
  manage.py
  issues.json
  reporters.json
  devtrack/
    settings.py
    urls.py
  issues/
    models.py    # BaseEntity, Reporter, Issue, CriticalIssue, LowPriorityIssue
    storage.py   # JSON read/write helpers
    views.py     # HTTP handlers for /api/reporters/ and /api/issues/
    urls.py      # App URL routing
    tests.py     # Unit and endpoint tests
```

## How to Run

1. **Create and activate a virtual environment** (or use the existing `.venv`):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install Django**:
   ```powershell
   pip install django
   ```
3. **Run the development server**:
   ```powershell
   cd devtrack
   python manage.py runserver
   ```
   The API will be available at `http://127.0.0.1:8000/`.
4. **Run the automated test suite**:
   ```powershell
   cd devtrack
   python manage.py test
   ```

## API Endpoints

### Reporters
- **`POST /api/reporters/`** — Create a new reporter.
  - Request body: `{"id": 1, "name": "Ada Lovelace", "email": "ada@example.com", "team": "backend"}` (`id` is optional and auto-incremented if omitted).
  - Returns `201 Created` with the saved reporter, or `400 Bad Request` on validation/duplicate ID errors.
- **`GET /api/reporters/`** — List all reporters (`200 OK`).
- **`GET /api/reporters/?id=1`** — Fetch a single reporter by ID (`200 OK`), or `404 Not Found` if missing.

### Issues
- **`POST /api/issues/`** — Create a new issue.
  - Request body:
    ```json
    {
      "id": 1,
      "title": "Login button not working on mobile",
      "description": "Users on iOS 17 cannot tap the login button",
      "status": "open",
      "priority": "critical",
      "reporter_id": 1
    }
    ```
  - Allowed `status` values: `open`, `in_progress`, `resolved`, `closed`.
  - Allowed `priority` values: `low`, `medium`, `high`, `critical`.
  - Instantiates `CriticalIssue` (`critical`), `LowPriorityIssue` (`low`), or `Issue` (`medium`/`high`), validates fields, persists to `issues.json`, and returns `201 Created` with a polymorphic `message` from `describe()`.
- **`GET /api/issues/`** — List all issues (`200 OK`).
- **`GET /api/issues/?id=1`** — Fetch a single issue by ID (`200 OK`), or `404 Not Found` if missing.
- **`GET /api/issues/?status=open`** — List issues filtered by `status` (`200 OK`), or `400 Bad Request` if the status filter is invalid.

## Design Decision

**Keeping domain modeling and validation inside OOP classes (`issues/models.py`) separated from HTTP and storage concerns (`views.py` / `storage.py`)**:
Instead of validating raw dictionaries directly inside view functions, `Reporter` and `Issue` inherit from the abstract base class `BaseEntity`, which enforces a `validate()` contract and provides shared `to_dict()` serialization. Priority-specific messaging is implemented via inheritance and method overriding (`CriticalIssue.describe()` and `LowPriorityIssue.describe()`), so views simply select the right class and call `validate()`, `to_dict()`, and `describe()` without duplicating conditional formatting or validation rules.

## Postman Verification

> Add screenshots from your Postman test runs here (at least one success response such as `201 Created` on `POST /api/issues/` and one failure response such as `400 Bad Request` or `404 Not Found`) before pushing to GitHub.
