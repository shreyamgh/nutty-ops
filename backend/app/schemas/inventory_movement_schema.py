from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class InventoryMovementResponse(BaseModel):
    id: UUID
    product_id: UUID
    warehouse_id: UUID | None = None

    change_quantity: Decimal

    movement_type: str
    reference_type: str | None = None
    reference_id: str | None = None
    note: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True