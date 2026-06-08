from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from datetime import date


class ProductionMaterialCreate(BaseModel):
    product_id: UUID
    quantity_used: int


class ProductionBatchCreate(BaseModel):
    batch_code: str
    output_product_id: UUID
    warehouse_id: UUID
    output_quantity: int
    materials: list[ProductionMaterialCreate]
    manufactured_date: date
    expiry_date: date

    supervisor_name: str | None = None
    note: str | None = None


class ProductionMaterialResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity_used: int

    class Config:
        from_attributes = True


class ProductionBatchResponse(BaseModel):
    id: UUID
    batch_code: str
    output_product_id: UUID
    warehouse_id: UUID
    output_quantity: int
    status: str
    manufactured_date: date
    expiry_date: date

    batch_status: str
    supervisor_name: str | None = None
    note: str | None = None
    created_at: datetime
    materials: list[ProductionMaterialResponse]

    class Config:
        from_attributes = True