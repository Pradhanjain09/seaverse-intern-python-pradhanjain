import csv
import json
import logging
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models import Listing
from app.schemas import ListingCreate
from app.services.area import to_square_feet


logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")


def import_csv(
    source: Path,
    error_file: Path,
    session_factory: Callable[[], Session] = SessionLocal,
) -> tuple[int, int]:
    if not source.is_file():
        raise FileNotFoundError(f"CSV file not found: {source}")

    errors: list[dict[str, str | int]] = []
    imported = 0
    with session_factory() as db, source.open(newline="", encoding="utf-8") as file:
        for row_number, row in enumerate(csv.DictReader(file), start=2):
            try:
                payload = ListingCreate.model_validate(row)
                listing = Listing(
                    **payload.model_dump(),
                    area_sqft=to_square_feet(payload.area_value, payload.area_unit.value),
                )
                db.add(listing)
                db.commit()
                imported += 1
            except (ValidationError, SQLAlchemyError, ValueError) as exc:
                db.rollback()
                if isinstance(exc, ValidationError):
                    reason = json.dumps(
                        [
                            {
                                "location": ".".join(str(part) for part in error["loc"]),
                                "message": error["msg"],
                                "type": error["type"],
                            }
                            for error in exc.errors(include_input=False)
                        ]
                    )
                else:
                    reason = type(exc).__name__
                errors.append({"row_number": row_number, "column": "row", "reason": reason})

    with error_file.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["row_number", "column", "reason"])
        writer.writeheader()
        writer.writerows(errors)
    return imported, len(errors)


def main() -> None:
    project_root = Path(__file__).resolve().parents[1]
    source = project_root / "sample_listings.csv"
    error_file = project_root / "import_errors.csv"
    imported, failed = import_csv(source, error_file)
    logging.info("%s imported, %s failed; errors written to %s", imported, failed, error_file)


if __name__ == "__main__":
    main()
