from pydantic import BaseModel
from decimal import Decimal
from uuid import UUID
from datetime import datetime


class ProductCreate(BaseModel):
    name: str
    sku: str
    category: str | None = None
    price: Decimal
    stock_quantity: int = 0
    reorder_level: int = 10


class ProductResponse(ProductCreate):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True