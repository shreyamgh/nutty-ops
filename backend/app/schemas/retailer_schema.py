from pydantic import BaseModel
from decimal import Decimal
from uuid import UUID
from datetime import datetime


class RetailerCreate(BaseModel):
    business_name: str
    owner_name: str | None = None
    phone: str
    city: str | None = None
    outstanding_balance: Decimal = 0


class RetailerResponse(RetailerCreate):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True