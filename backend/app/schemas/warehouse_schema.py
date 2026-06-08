from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class WarehouseCreate(BaseModel):
    name: str
    location: str | None = None


class WarehouseResponse(WarehouseCreate):
    id: UUID
    created_at: datetime

    class Config:
        from_attributes = True