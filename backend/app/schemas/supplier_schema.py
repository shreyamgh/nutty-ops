from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class SupplierBase(BaseModel):
    business_name: str = Field(min_length=2, max_length=150)
    contact_person: str | None = Field(default=None, max_length=100)
    phone: str = Field(min_length=10, max_length=10)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=100)
    gst_number: str | None = Field(default=None, max_length=15)
    outstanding_balance: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("business_name", "contact_person", "city")
    @classmethod
    def strip_text_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()

        if not cleaned_value:
            return None

        return cleaned_value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str) -> str:
        cleaned_value = value.strip()

        if not cleaned_value.isdigit():
            raise ValueError("Phone number must contain only digits")

        if len(cleaned_value) != 10:
            raise ValueError("Phone number must contain exactly 10 digits")

        return cleaned_value

    @field_validator("gst_number")
    @classmethod
    def validate_gst_number(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip().upper()

        if not cleaned_value:
            return None

        if len(cleaned_value) != 15:
            raise ValueError("GST number must contain exactly 15 characters")

        if not cleaned_value.isalnum():
            raise ValueError("GST number must be alphanumeric")

        return cleaned_value


class SupplierCreate(SupplierBase):
    pass


class SupplierUpdate(BaseModel):
    business_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=150,
    )
    contact_person: str | None = Field(default=None, max_length=100)
    phone: str | None = Field(default=None, min_length=10, max_length=10)
    email: EmailStr | None = None
    city: str | None = Field(default=None, max_length=100)
    gst_number: str | None = Field(default=None, max_length=15)
    outstanding_balance: Decimal | None = Field(
        default=None,
        ge=0,
        max_digits=10,
        decimal_places=2,
    )

    @field_validator("business_name", "contact_person", "city")
    @classmethod
    def strip_text_fields(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()

        if not cleaned_value:
            return None

        return cleaned_value

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()

        if not cleaned_value.isdigit():
            raise ValueError("Phone number must contain only digits")

        if len(cleaned_value) != 10:
            raise ValueError("Phone number must contain exactly 10 digits")

        return cleaned_value

    @field_validator("gst_number")
    @classmethod
    def validate_gst_number(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip().upper()

        if not cleaned_value:
            return None

        if len(cleaned_value) != 15:
            raise ValueError("GST number must contain exactly 15 characters")

        if not cleaned_value.isalnum():
            raise ValueError("GST number must be alphanumeric")

        return cleaned_value


class SupplierResponse(SupplierBase):
    id: UUID
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)