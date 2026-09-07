from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

from app.core.constants.finance import PaymentMethod


class SupplierPaymentCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    supplier_id: UUID

    payment_date: date

    payment_method: str = Field(
        min_length=2,
        max_length=50,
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

    remarks: str | None = None

    @field_validator(
        "payment_method",
        "reference_number",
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


class SupplierPaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    supplier_id: UUID
    payment_date: date
    amount: Decimal
    payment_method: str
    reference_number: str | None
    remarks: str | None


class SupplierLedgerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    supplier_id: UUID
    purchase_order_id: UUID | None
    goods_receipt_id: UUID | None
    payment_id: UUID | None
    entry_type: str
    amount: Decimal
    balance_after: Decimal
    remarks: str | None
    created_at: datetime


class SupplierPaymentPostingResponse(BaseModel):
    payment: SupplierPaymentResponse
    ledger_entry: SupplierLedgerResponse
    outstanding_balance: Decimal


class SupplierOutstandingResponse(BaseModel):
    supplier_id: UUID
    business_name: str
    outstanding_balance: Decimal