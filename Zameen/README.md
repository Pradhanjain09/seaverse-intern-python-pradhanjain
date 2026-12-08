# Zameen IQ Listings Service

A practice FastAPI backend for land and property listings. All example and test data must be fictional; tests use the obviously fake phone number `9000000001`.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The service defaults to local SQLite. Change `DATABASE_URL` in your existing local `.env` if needed, and do not commit that file.

Open http://127.0.0.1:8000/docs for the interactive API documentation.

## Implemented

- `GET /health` and listing create, read, update, and soft-delete endpoints.
- Listing filters, search, sorting, and pagination.
- Area-unit conversion to square feet and masked owner phone numbers in responses.
- Listing status transitions with invalid transitions rejected.
- CSV import utility at `scripts/import_csv.py`, with 30 fictional rows in `sample_listings.csv`.
- Focused API tests using an isolated in-memory SQLite database.

Run the tests with:

```powershell
python -m pytest -q
```

## Configuration and scope

The database URL defaults to local SQLite and can be overridden with `DATABASE_URL` in a local `.env` file. No `.env.example` is included to avoid maintaining a duplicate configuration file; see `app/config.py` for the default.

The importer writes row-level failures to `import_errors.csv`. Authentication, authorization, database migrations, and production deployment configuration are outside the current practice-service scope.

