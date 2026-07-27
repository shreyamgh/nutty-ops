from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class PurchaseOrderItemCreate(BaseModel):
    product_id: UUID

    quantity: int = Field(
        gt=0,
        description="Quantity must be greater than zero",
    )

    unit_cost: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
        description="Unit cost must be greater than zero",
    )

    tax_rate: Decimal = Field(
        default=Decimal("0.00"),
        ge=0,
        le=100,
        max_digits=5,
        decimal_places=2,
    )


class PurchaseOrderCreate(BaseModel):
    po_number: str = Field(
        min_length=2,
        max_length=50,
    )

    supplier_id: UUID
    warehouse_id: UUID

    order_date: date
    expected_delivery_date: date | None = None

    payment_status: str = "pending"

    notes: str | None = Field(
        default=None,
        max_length=500,
    )

    items: list[PurchaseOrderItemCreate] = Field(
        min_length=1,
    )

    @field_validator("po_number")
    @classmethod
    def normalize_po_number(cls, value: str) -> str:
        cleaned_value = value.strip().upper()

        if not cleaned_value:
            raise ValueError("Purchase order number is required")

        return cleaned_value

    @field_validator("payment_status")
    @classmethod
    def validate_payment_status(cls, value: str) -> str:
        allowed_statuses = {
            "pending",
            "partially_paid",
            "paid",
        }

        normalized_value = value.strip().lower()

        if normalized_value not in allowed_statuses:
            raise ValueError(
                "Payment status must be pending, partially_paid, or paid"
            )

        return normalized_value

    @field_validator("notes")
    @classmethod
    def normalize_notes(cls, value: str | None) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()

        return cleaned_value or None

    @model_validator(mode="after")
    def validate_purchase_order(self):
        if (
            self.expected_delivery_date is not None
            and self.expected_delivery_date < self.order_date
        ):
            raise ValueError(
                "Expected delivery date cannot be before the order date"
            )

        product_ids = [
            item.product_id
            for item in self.items
        ]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError(
                "The same product cannot appear more than once "
                "in a purchase order"
            )

        return self


class PurchaseOrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity: int

    unit_cost: Decimal
    tax_rate: Decimal

    line_subtotal: Decimal
    tax_amount: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class PurchaseOrderResponse(BaseModel):
    id: UUID
    po_number: str

    supplier_id: UUID
    warehouse_id: UUID

    order_date: date
    expected_delivery_date: date | None

    status: str

    subtotal: Decimal
    tax_amount: Decimal
    total_amount: Decimal

    payment_status: str

    notes: str | None
    created_at: datetime

    items: list[PurchaseOrderItemResponse]

    model_config = ConfigDict(from_attributes=True)