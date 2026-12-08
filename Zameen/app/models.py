from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum

from sqlalchemy import Boolean, DateTime, Enum as SqlEnum, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PropertyType(str, Enum):
    agricultural_land = "agricultural_land"
    residential_plot = "residential_plot"
    commercial_plot = "commercial_plot"
    house = "house"
    apartment = "apartment"


class AreaUnit(str, Enum):
    sq_ft = "sq_ft"
    sq_m = "sq_m"
    acre = "acre"
    hectare = "hectare"
    guntha = "guntha"
    cent = "cent"


class ListingStatus(str, Enum):
    draft = "draft"
    submitted = "submitted"
    verified = "verified"
    rejected = "rejected"


class Listing(Base):
    __tablename__ = "listings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    property_type: Mapped[PropertyType] = mapped_column(SqlEnum(PropertyType), nullable=False)
    state: Mapped[str] = mapped_column(String(80), nullable=False)
    district: Mapped[str] = mapped_column(String(60), nullable=False)
    locality: Mapped[str | None] = mapped_column(String(120), nullable=True)
    survey_number: Mapped[str | None] = mapped_column(String(30), nullable=True)
    area_value: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    area_unit: Mapped[AreaUnit] = mapped_column(SqlEnum(AreaUnit), nullable=False)
    area_sqft: Mapped[Decimal] = mapped_column(Numeric(14, 2), nullable=False)
    price_inr: Mapped[int] = mapped_column(Integer, nullable=False)
    owner_name: Mapped[str] = mapped_column(String(80), nullable=False)
    owner_phone: Mapped[str] = mapped_column(String(10), nullable=False)
    status: Mapped[ListingStatus] = mapped_column(
        SqlEnum(ListingStatus), default=ListingStatus.draft, nullable=False
    )
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
