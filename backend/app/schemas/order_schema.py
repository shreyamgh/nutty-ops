from pydantic import BaseModel
from uuid import UUID
from decimal import Decimal
from datetime import datetime


class OrderItemCreate(BaseModel):
    product_id: UUID
    quantity: int


class OrderCreate(BaseModel):
    retailer_id: UUID
    warehouse_id: UUID
    items: list[OrderItemCreate]
    status: str = "pending"
    payment_status: str = "pending"


class OrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID
    quantity: int
    unit_price: Decimal
    line_total: Decimal

    class Config:
        from_attributes = True


class OrderResponse(BaseModel):
    id: UUID
    retailer_id: UUID
    total_amount: Decimal
    status: str
    payment_status: str
    created_at: datetime
    items: list[OrderItemResponse]

    class Config:
        from_attributes = True