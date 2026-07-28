import uuid

from sqlalchemy import (
    Column,
    DateTime,
    Numeric,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.database.db import Base


class Retailer(Base):
    __tablename__ = "retailers"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    business_name = Column(
        String(150),
        nullable=False,
    )

    owner_name = Column(
        String(150),
        nullable=True,
    )

    phone = Column(
        String(20),
        unique=True,
        nullable=False,
    )

    city = Column(
        String(100),
        nullable=True,
    )

    outstanding_balance = Column(
        Numeric(14, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )