from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class InventoryAdjust(BaseModel):
    product_id: UUID
    warehouse_id: UUID
    change_quantity: int
    movement_type: str
    note: str | None = None
    reference_type: str | None = None
    reference_id: str | None = None

class InventoryTransfer(BaseModel):
    product_id: UUID
    from_warehouse_id: UUID
    to_warehouse_id: UUID
    quantity: int
    note: str | None = None
    reference_id: str | None = None


class InventoryResponse(BaseModel):
    id: UUID
    product_id: UUID
    warehouse_id: UUID
    current_stock: int
    updated_at: datetime

    class Config:
        from_attributes = True