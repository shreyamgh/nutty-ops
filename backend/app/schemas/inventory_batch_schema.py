from pydantic import BaseModel
from uuid import UUID
from datetime import date, datetime


class InventoryBatchResponse(BaseModel):
    id: UUID
    production_batch_id: UUID
    product_id: UUID
    warehouse_id: UUID
    batch_code: str
    available_quantity: int
    manufactured_date: date
    expiry_date: date
    status: str
    created_at: datetime

    class Config:
        from_attributes = True