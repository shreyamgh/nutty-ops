import uuid

from sqlalchemy import Column, String, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.database.db import Base


class SalesRep(Base):
    __tablename__ = "sales_reps"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    name = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    region = Column(String, nullable=True)

    status = Column(String, default="ACTIVE")

    created_at = Column(DateTime(timezone=True), server_default=func.now())