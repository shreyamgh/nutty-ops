from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class InventoryMovementResponse(BaseModel):
    id: UUID
    product_id: UUID
    change_quantity: int
    movement_type: str
    note: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True