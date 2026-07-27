from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class InventoryAdjust(BaseModel):
    product_id: UUID
    warehouse_id: UUID

    change_quantity: Decimal = Field(
        ne=0,
    )

    movement_type: str
    note: str | None = None
    reference_type: str | None = None
    reference_id: str | None = None


class InventoryTransfer(BaseModel):
    product_id: UUID
    from_warehouse_id: UUID
    to_warehouse_id: UUID

    quantity: Decimal = Field(
        gt=0,
    )

    note: str | None = None
    reference_id: str | None = None


class InventoryResponse(BaseModel):
    id: UUID
    product_id: UUID
    warehouse_id: UUID
    current_stock: Decimal
    updated_at: datetime

    class Config:
        from_attributes = True