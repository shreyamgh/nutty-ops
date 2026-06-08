from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class SalesRepCreate(BaseModel):
    name: str
    phone: str | None = None
    region: str | None = None


class SalesRepResponse(BaseModel):
    id: UUID
    name: str
    phone: str | None = None
    region: str | None = None
    status: str
    created_at: datetime

    class Config:
        from_attributes = True