# Walkthrough

This walkthrough describes the current implementation at a component level. The goal is to understand the request flow and be able to explain each part during a live walkthrough.

## `app/main.py`

This is the application entry point. Uvicorn imports the `app` object from this file. It registers the listings router, creates the database tables, and exposes the health endpoint.

| Line | What it does | Why |
| --- | --- | --- |
| `from fastapi import FastAPI` | Imports FastAPI's application class. | The project needs an HTTP API. |
| `app = FastAPI(...)` | Creates the API application and sets its metadata. | FastAPI uses this object to register routes and generate `/docs`. |
| `@app.get("/health")` | Registers a GET route. | A health endpoint is a simple way to verify the service is running. |
| `def health...` | Returns a small JSON-compatible dictionary. | The required response is `{ "status": "ok" }`. |

## Request flow

1. `app/routers/listings.py` receives the HTTP request and uses `get_db` to obtain a SQLAlchemy session.
2. `app/schemas.py` validates input. `app/models.py` maps listings and their status and area-unit values to database columns.
3. `app/services/area.py` converts measurements to square feet and masks phone numbers before the response is returned.
4. `tests/test_api.py` exercises the health endpoint, listing behavior, validation, status transitions, soft deletion, and area conversion using an isolated in-memory SQLite database.

All names, locations, and phone numbers used in tests must be fictional.

## Structure decisions

- `app/data/states.py` keeps the supported states and union territories in one reusable location instead of embedding the list in the request-schema module.
- `app/services/status.py` contains allowed listing-status transitions so the router handles HTTP behavior while the workflow rules stay independently testable.
- `sample_listings.csv` contains 30 fictional rows for exercising the importer and its error report.
- `__init__.py` package-marker files are omitted to match the suggested tree; Python namespace packages allow these modules to be imported when commands run from the project root.
- `.env.example` is omitted to avoid duplicating the existing `.env`, as requested. The SQLite default is defined in `app/config.py`; the local `.env` remains excluded from Git.

