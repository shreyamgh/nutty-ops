from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)


class RetailerCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    business_name: str = Field(
        min_length=2,
        max_length=150,
    )
    owner_name: str | None = Field(
        default=None,
        max_length=150,
    )
    phone: str = Field(
        min_length=7,
        max_length=20,
    )
    city: str | None = Field(
        default=None,
        max_length=100,
    )

    @field_validator(
        "business_name",
        "owner_name",
        "phone",
        "city",
        mode="before",
    )
    @classmethod
    def strip_strings(cls, value):
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None

        return value

    @field_validator("business_name")
    @classmethod
    def validate_business_name(cls, value: str) -> str:
        if not value:
            raise ValueError("Business name is required")

        return value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        if not value:
            raise ValueError("Phone number is required")

        return value


class RetailerUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    business_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    owner_name: str | None = Field(
        default=None,
        max_length=150,
    )
    phone: str | None = Field(
        default=None,
        min_length=7,
        max_length=20,
    )
    city: str | None = Field(
        default=None,
        max_length=100,
    )

    @field_validator(
        "business_name",
        "owner_name",
        "phone",
        "city",
        mode="before",
    )
    @classmethod
    def strip_strings(cls, value):
        if isinstance(value, str):
            cleaned = value.strip()
            return cleaned or None

        return value


class RetailerResponse(BaseModel):
    id: UUID
    business_name: str
    owner_name: str | None
    phone: str
    city: str | None
    outstanding_balance: Decimal
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)