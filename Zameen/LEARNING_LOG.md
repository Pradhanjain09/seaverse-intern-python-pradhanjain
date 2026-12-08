# Learning log

## Day 1 — Project foundation

- **Did:** Read the project brief and set up the FastAPI application, configuration, and SQLite/SQLAlchemy database connection.
- **Learned:** How FastAPI registers routes and provides database sessions through dependencies.
- **Blocked:** Nothing; the basic service and health endpoint were ready to run.

## Day 2 — Listings and validation

- **Did:** Built listing models and request/response schemas, including property and area-unit types, input validation, and square-foot conversions.
- **Learned:** How Pydantic validation works with SQLAlchemy models, and why API data should be validated before it is stored.
- **Blocked:** Nothing; listing data and supported area conversions were defined.

## Day 3 — API behavior and verification

- **Did:** Completed listing create, read, update, delete, filtering, sorting, pagination, and status-transition behavior; added API tests and fixed validation-error serialization.
- **Learned:** How to verify API behavior with FastAPI's test client and isolate tests with a temporary SQLite database.
- **Blocked:** No automated tests existed at the start of the day, so focused coverage had to be added before behavior could be verified.

