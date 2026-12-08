from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.data.states import INDIAN_STATES_AND_UTS
from app.models import AreaUnit, ListingStatus, PropertyType


def normalize_indian_phone(value: str) -> str:
    digits = value.replace(" ", "").replace("-", "")
    if digits.startswith("+91"):
        digits = digits[3:]
    if len(digits) != 10 or not digits.isdigit() or digits[0] not in "6789":
        raise ValueError("owner_phone must be a valid 10-digit Indian mobile number")
    return digits


class ListingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=5, max_length=120)
    property_type: PropertyType
    state: str
    district: str = Field(min_length=2, max_length=60)
    locality: str | None = Field(default=None, max_length=120)
    survey_number: str | None = Field(default=None, max_length=30)
    area_value: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    area_unit: AreaUnit
    price_inr: int = Field(gt=0)
    owner_name: str = Field(min_length=2, max_length=80)
    owner_phone: str

    @field_validator("state")
    @classmethod
    def validate_state(cls, value: str) -> str:
        if value not in INDIAN_STATES_AND_UTS:
            raise ValueError("state must be a valid Indian state or union territory")
        return value

    @field_validator("owner_phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        return normalize_indian_phone(value)


class ListingUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=5, max_length=120)
    locality: str | None = Field(default=None, max_length=120)
    survey_number: str | None = Field(default=None, max_length=30)
    area_value: Decimal | None = Field(default=None, gt=0, max_digits=12, decimal_places=2)
    area_unit: AreaUnit | None = None
    price_inr: int | None = Field(default=None, gt=0)
    owner_name: str | None = Field(default=None, min_length=2, max_length=80)
    owner_phone: str | None = None

    @field_validator("owner_phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return normalize_indian_phone(value)

    @model_validator(mode="after")
    def validate_update_fields(self) -> "ListingUpdate":
        if not self.model_fields_set:
            raise ValueError("at least one field must be provided")
        non_nullable_fields = {
            "title", "area_value", "area_unit", "price_inr", "owner_name", "owner_phone"
        }
        for field_name in non_nullable_fields.intersection(self.model_fields_set):
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null")
        return self


class StatusChange(BaseModel):
    status: ListingStatus


class ListingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    property_type: PropertyType
    state: str
    district: str
    locality: str | None
    survey_number: str | None
    area_value: Decimal
    area_unit: AreaUnit
    area_sqft: Decimal
    price_inr: int
    price_per_sqft: Decimal
    owner_name: str
    owner_phone_masked: str
    status: ListingStatus
    created_at: datetime
    updated_at: datetime


class ListingListResponse(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[ListingResponse]
