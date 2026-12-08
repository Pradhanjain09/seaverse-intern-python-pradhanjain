import csv
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Listing, ListingStatus
from app.services.area import to_square_feet
from app.services.status import can_transition
from scripts.import_csv import import_csv


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    testing_session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = testing_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.pop(get_db, None)
    engine.dispose()


def valid_listing():
    return {
        "title": "Green farmland",
        "property_type": "agricultural_land",
        "state": "Punjab",
        "district": "Ludhiana",
        "locality": "Sample locality",
        "survey_number": "S-100",
        "area_value": "2.5",
        "area_unit": "acre",
        "price_inr": 500000,
        "owner_name": "Sample Owner",
        "owner_phone": "9000000001",
    }


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_list_and_filter(client):
    create_response = client.post("/listings", json=valid_listing())
    assert create_response.status_code == 201
    listing = create_response.json()
    assert listing["area_sqft"] == "108900.00"
    assert listing["price_per_sqft"] == "4.59"
    assert listing["owner_phone_masked"] == "******0001"

    list_response = client.get("/listings", params={"state": "Punjab", "status": "draft"})
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert list_response.json()["items"][0]["id"] == listing["id"]


def test_get_one_returns_the_created_listing(client):
    created = client.post("/listings", json=valid_listing()).json()

    response = client.get(f"/listings/{created['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["title"] == created["title"]


def test_validation_and_status_transitions(client):
    invalid_phone = valid_listing()
    invalid_phone["owner_phone"] = "not-a-real-phone"
    response = client.post("/listings", json=invalid_phone)
    assert response.status_code == 422
    assert response.json()["error"] == "validation_error"

    listing = client.post("/listings", json=valid_listing()).json()
    listing_id = listing["id"]
    submitted = client.post(f"/listings/{listing_id}/status", json={"status": "submitted"})
    assert submitted.status_code == 200
    assert submitted.json()["status"] == "submitted"

    verified = client.post(f"/listings/{listing_id}/status", json={"status": "verified"})
    assert verified.status_code == 200

    invalid_transition = client.post(
        f"/listings/{listing_id}/status", json={"status": "draft"}
    )
    assert invalid_transition.status_code == 409


def test_update_recalculates_area_and_rejects_nulls(client):
    listing = client.post("/listings", json=valid_listing()).json()
    listing_id = listing["id"]

    updated = client.patch(
        f"/listings/{listing_id}",
        json={"area_value": "1", "area_unit": "sq_m"},
    )
    assert updated.status_code == 200
    assert updated.json()["area_sqft"] == "10.76"

    null_title = client.patch(f"/listings/{listing_id}", json={"title": None})
    assert null_title.status_code == 422
    empty_update = client.patch(f"/listings/{listing_id}", json={})
    assert empty_update.status_code == 422
    unknown_field = client.patch(f"/listings/{listing_id}", json={"unknown": "value"})
    assert unknown_field.status_code == 422


def test_submitted_listing_cannot_be_updated(client):
    listing = client.post("/listings", json=valid_listing()).json()
    listing_id = listing["id"]
    client.post(f"/listings/{listing_id}/status", json={"status": "submitted"})

    response = client.patch(f"/listings/{listing_id}", json={"title": "Changed title"})

    assert response.status_code == 409


def test_delete_hides_listing(client):
    listing = client.post("/listings", json=valid_listing()).json()
    listing_id = listing["id"]

    deleted = client.delete(f"/listings/{listing_id}")
    assert deleted.status_code == 204
    assert client.get(f"/listings/{listing_id}").status_code == 404
    assert client.get("/listings").json()["total"] == 0


@pytest.mark.parametrize(
    ("unit", "expected"),
    [
        ("sq_ft", Decimal("1.00")),
        ("sq_m", Decimal("10.76")),
        ("acre", Decimal("43560.00")),
        ("hectare", Decimal("107639.10")),
        ("guntha", Decimal("1089.00")),
        ("cent", Decimal("435.60")),
    ],
)
def test_area_conversions(unit, expected):
    assert to_square_feet(Decimal("1"), unit) == expected


@pytest.mark.parametrize(
    ("current", "target", "allowed"),
    [
        (ListingStatus.draft, ListingStatus.submitted, True),
        (ListingStatus.submitted, ListingStatus.verified, True),
        (ListingStatus.submitted, ListingStatus.rejected, True),
        (ListingStatus.rejected, ListingStatus.draft, True),
        (ListingStatus.draft, ListingStatus.verified, False),
        (ListingStatus.rejected, ListingStatus.submitted, False),
        (ListingStatus.verified, ListingStatus.draft, False),
    ],
)
def test_status_transition_rules(current, target, allowed):
    assert can_transition(current, target) is allowed


def test_search_filters_sorting_and_pagination_work_together(client):
    first = valid_listing()
    second = valid_listing()
    second.update({"title": "Green orchard", "price_inr": 300000, "area_value": "1"})
    third = valid_listing()
    third.update({"title": "Blue farmland", "state": "Haryana"})
    for listing in (first, second, third):
        assert client.post("/listings", json=listing).status_code == 201

    filters = {
        "state": "Punjab",
        "district": "Ludhiana",
        "property_type": "agricultural_land",
        "status": "draft",
        "min_price": 250000,
        "max_price": 550000,
        "min_area_sqft": 40000,
        "max_area_sqft": 110000,
        "q": "Green",
        "sort": "price_desc",
        "limit": 1,
    }
    first_page = client.get("/listings", params=filters).json()
    second_page = client.get("/listings", params={**filters, "offset": 1}).json()

    assert first_page["total"] == 2
    assert first_page["items"][0]["price_inr"] == 500000
    assert second_page["items"][0]["price_inr"] == 300000


def test_importer_processes_thirty_rows_and_reports_invalid_rows(tmp_path):
    project_root = Path(__file__).resolve().parents[1]
    sample_path = project_root / "sample_listings.csv"
    with sample_path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 30

    rows[0]["owner_phone"] = "not-a-real-phone"
    rows[1]["state"] = "Not a real state"
    source = tmp_path / "input.csv"
    error_file = tmp_path / "errors.csv"
    with source.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    testing_session_local = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    imported, failed = import_csv(source, error_file, testing_session_local)

    assert (imported, failed) == (28, 2)
    with testing_session_local() as db:
        assert db.scalar(select(func.count()).select_from(Listing)) == 28
    with error_file.open(newline="", encoding="utf-8") as file:
        errors = list(csv.DictReader(file))
    assert [error["row_number"] for error in errors] == ["2", "3"]
    assert "not-a-real-phone" not in error_file.read_text(encoding="utf-8")
    engine.dispose()
    with pytest.raises(ValueError, match="unsupported area unit"):
        to_square_feet(Decimal("1"), "unknown")
