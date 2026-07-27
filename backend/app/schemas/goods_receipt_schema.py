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


class GoodsReceiptItemCreate(BaseModel):
    purchase_order_item_id: UUID
    product_id: UUID

    received_quantity: int = Field(gt=0)
    accepted_quantity: int = Field(ge=0)
    rejected_quantity: int = Field(default=0, ge=0)

    @model_validator(mode="after")
    def validate_quantities(self):
        if (
            self.accepted_quantity + self.rejected_quantity
            != self.received_quantity
        ):
            raise ValueError(
                "Accepted quantity plus rejected quantity "
                "must equal received quantity"
            )

        return self


class GoodsReceiptCreate(BaseModel):
    grn_number: str = Field(
        min_length=2,
        max_length=50,
    )

    purchase_order_id: UUID
    receipt_date: date

    invoice_number: str | None = Field(
        default=None,
        max_length=100,
    )

    notes: str | None = Field(
        default=None,
        max_length=500,
    )

    items: list[GoodsReceiptItemCreate] = Field(
        min_length=1,
    )

    @field_validator("grn_number")
    @classmethod
    def normalize_grn_number(cls, value: str) -> str:
        cleaned_value = value.strip().upper()

        if not cleaned_value:
            raise ValueError("GRN number is required")

        return cleaned_value

    @field_validator("invoice_number", "notes")
    @classmethod
    def normalize_optional_text(
        cls,
        value: str | None,
    ) -> str | None:
        if value is None:
            return None

        cleaned_value = value.strip()

        return cleaned_value or None

    @model_validator(mode="after")
    def validate_items(self):
        purchase_order_item_ids = [
            item.purchase_order_item_id
            for item in self.items
        ]

        if (
            len(purchase_order_item_ids)
            != len(set(purchase_order_item_ids))
        ):
            raise ValueError(
                "The same purchase order item cannot appear "
                "more than once in a goods receipt"
            )

        return self


class GoodsReceiptItemResponse(BaseModel):
    id: UUID
    purchase_order_item_id: UUID
    product_id: UUID

    received_quantity: int
    accepted_quantity: int
    rejected_quantity: int

    unit_cost: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class GoodsReceiptResponse(BaseModel):
    id: UUID
    grn_number: str

    purchase_order_id: UUID
    supplier_id: UUID
    warehouse_id: UUID

    receipt_date: date
    invoice_number: str | None

    status: str
    total_amount: Decimal

    notes: str | None
    created_at: datetime

    items: list[GoodsReceiptItemResponse]

    model_config = ConfigDict(from_attributes=True)