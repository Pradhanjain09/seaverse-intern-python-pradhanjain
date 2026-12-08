from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Listing, ListingStatus
from app.schemas import (
    ListingCreate,
    ListingListResponse,
    ListingResponse,
    ListingUpdate,
    StatusChange,
)
from app.services.area import mask_phone, to_square_feet
from app.services.status import can_transition


router = APIRouter(prefix="/listings", tags=["listings"])


def to_response(listing: Listing) -> ListingResponse:
    if listing.area_sqft <= 0:
        raise ValueError("listing area must be greater than zero square feet")
    return ListingResponse(
        id=listing.id,
        title=listing.title,
        property_type=listing.property_type,
        state=listing.state,
        district=listing.district,
        locality=listing.locality,
        survey_number=listing.survey_number,
        area_value=listing.area_value,
        area_unit=listing.area_unit,
        area_sqft=listing.area_sqft,
        price_inr=listing.price_inr,
        price_per_sqft=(Decimal(listing.price_inr) / listing.area_sqft).quantize(Decimal("0.01")),
        owner_name=listing.owner_name,
        owner_phone_masked=mask_phone(listing.owner_phone),
        status=listing.status,
        created_at=listing.created_at,
        updated_at=listing.updated_at,
    )


def get_listing_or_404(db: Session, listing_id: int) -> Listing:
    listing = db.get(Listing, listing_id)
    if listing is None or listing.is_deleted:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Listing not found")
    return listing


@router.post("", response_model=ListingResponse, status_code=status.HTTP_201_CREATED)
def create_listing(payload: ListingCreate, db: Session = Depends(get_db)) -> ListingResponse:
    listing_data = payload.model_dump()
    listing = Listing(
        **listing_data,
        area_sqft=to_square_feet(payload.area_value, payload.area_unit.value),
    )
    db.add(listing)
    db.commit()
    db.refresh(listing)
    return to_response(listing)


@router.get("", response_model=ListingListResponse)
def list_listings(
    state: str | None = None,
    district: str | None = None,
    property_type: str | None = None,
    listing_status: ListingStatus | None = Query(default=None, alias="status"),
    min_price: int | None = Query(default=None, gt=0),
    max_price: int | None = Query(default=None, gt=0),
    min_area_sqft: Decimal | None = Query(default=None, gt=0),
    max_area_sqft: Decimal | None = Query(default=None, gt=0),
    q: str | None = None,
    sort: str = Query(default="newest"),
    limit: int = Query(default=20, ge=1, le=50),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> ListingListResponse:
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=422, detail="min_price cannot exceed max_price")
    if min_area_sqft is not None and max_area_sqft is not None and min_area_sqft > max_area_sqft:
        raise HTTPException(status_code=422, detail="min_area_sqft cannot exceed max_area_sqft")

    query = select(Listing).where(Listing.is_deleted.is_(False))
    if state:
        query = query.where(Listing.state == state)
    if district:
        query = query.where(Listing.district == district)
    if property_type:
        query = query.where(Listing.property_type == property_type)
    if listing_status:
        query = query.where(Listing.status == listing_status)
    if min_price is not None:
        query = query.where(Listing.price_inr >= min_price)
    if max_price is not None:
        query = query.where(Listing.price_inr <= max_price)
    if min_area_sqft is not None:
        query = query.where(Listing.area_sqft >= min_area_sqft)
    if max_area_sqft is not None:
        query = query.where(Listing.area_sqft <= max_area_sqft)
    if q:
        search = f"%{q}%"
        query = query.where(or_(Listing.title.ilike(search), Listing.locality.ilike(search)))

    ordering = {
        "price_asc": Listing.price_inr.asc(),
        "price_desc": Listing.price_inr.desc(),
        "area_desc": Listing.area_sqft.desc(),
        "newest": Listing.created_at.desc(),
    }.get(sort)
    if ordering is None:
        raise HTTPException(
            status_code=422,
            detail="sort must be price_asc, price_desc, newest, or area_desc",
        )

    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    listings = db.scalars(query.order_by(ordering).offset(offset).limit(limit)).all()
    return ListingListResponse(
        total=total,
        limit=limit,
        offset=offset,
        items=[to_response(listing) for listing in listings],
    )


@router.get("/{listing_id}", response_model=ListingResponse)
def get_listing(listing_id: int, db: Session = Depends(get_db)) -> ListingResponse:
    return to_response(get_listing_or_404(db, listing_id))


@router.patch("/{listing_id}", response_model=ListingResponse)
def update_listing(
    listing_id: int,
    payload: ListingUpdate,
    db: Session = Depends(get_db),
) -> ListingResponse:
    listing = get_listing_or_404(db, listing_id)
    if listing.status not in {ListingStatus.draft, ListingStatus.rejected}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only draft or rejected listings can be updated",
        )

    changes = payload.model_dump(exclude_unset=True)
    for key, value in changes.items():
        setattr(listing, key, value)
    if "area_value" in changes or "area_unit" in changes:
        listing.area_sqft = to_square_feet(listing.area_value, listing.area_unit.value)

    db.commit()
    db.refresh(listing)
    return to_response(listing)


@router.delete("/{listing_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_listing(listing_id: int, db: Session = Depends(get_db)) -> None:
    listing = get_listing_or_404(db, listing_id)
    listing.is_deleted = True
    db.commit()


@router.post("/{listing_id}/status", response_model=ListingResponse)
def change_status(
    listing_id: int,
    payload: StatusChange,
    db: Session = Depends(get_db),
) -> ListingResponse:
    listing = get_listing_or_404(db, listing_id)
    if not can_transition(listing.status, payload.status):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot change status from {listing.status.value} to {payload.status.value}",
        )
    listing.status = payload.status
    db.commit()
    db.refresh(listing)
    return to_response(listing)
