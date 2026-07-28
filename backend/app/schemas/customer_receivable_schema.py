from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.core.constants.finance import PaymentMethod


class CustomerPaymentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    retailer_id: UUID
    order_id: UUID | None = None

    payment_method: str = Field(
        min_length=2,
        max_length=30,
    )

    reference_number: str | None = Field(
        default=None,
        max_length=100,
    )

    amount: Decimal = Field(
        gt=Decimal("0.00"),
        max_digits=14,
        decimal_places=2,
    )

    received_by: str | None = Field(
        default=None,
        max_length=100,
    )

    remarks: str | None = None

    @field_validator(
        "payment_method",
        "reference_number",
        "received_by",
        "remarks",
        mode="before",
    )
    @classmethod
    def clean_strings(cls, value):
        if isinstance(value, str):
            value = value.strip()
            return value or None

        return value

    @field_validator("payment_method")
    @classmethod
    def validate_payment_method(cls, value: str) -> str:
        normalized = value.strip().lower()

        if normalized not in PaymentMethod.ALL:
            allowed = ", ".join(
                sorted(PaymentMethod.ALL)
            )

            raise ValueError(
                f"Payment method must be one of: {allowed}"
            )

        return normalized


class CustomerPaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    retailer_id: UUID
    order_id: UUID | None
    payment_method: str
    reference_number: str | None
    amount: Decimal
    received_by: str | None
    remarks: str | None
    received_at: datetime


class CustomerLedgerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    retailer_id: UUID
    order_id: UUID | None
    payment_id: UUID | None
    entry_type: str
    amount: Decimal
    balance_after: Decimal
    remarks: str | None
    created_at: datetime


class CustomerPaymentPostingResponse(BaseModel):
    payment: CustomerPaymentResponse
    ledger_entry: CustomerLedgerResponse
    outstanding_balance: Decimal
    order_payment_status: str | None


class CustomerOutstandingResponse(BaseModel):
    retailer_id: UUID
    business_name: str
    outstanding_balance: Decimal