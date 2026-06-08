from pydantic import BaseModel
from uuid import UUID


class OrderBatchAllocationResponse(BaseModel):
    id: UUID
    order_id: UUID
    inventory_batch_id: UUID
    allocated_quantity: int

    class Config:
        from_attributes = True