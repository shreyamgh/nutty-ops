from datetime import datetime
from uuid import UUID
from pydantic import BaseModel


class NotificationCreate(BaseModel):
    title: str
    message: str
    type: str = "SYSTEM"


class NotificationResponse(BaseModel):
    id: UUID
    title: str
    message: str
    type: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True