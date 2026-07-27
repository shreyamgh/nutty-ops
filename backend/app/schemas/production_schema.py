from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field




class ProductionBatchCreate(BaseModel):
    batch_code: str
    output_product_id: UUID
    warehouse_id: UUID

    output_quantity: int = Field(
        gt=0,
    )

    

    manufactured_date: date
    expiry_date: date

    supervisor_name: str | None = None
    note: str | None = None


class ProductionMaterialResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity_used: Decimal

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