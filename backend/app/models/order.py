import uuid

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    order_number = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    retailer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("retailers.id"),
        nullable=False,
    )

    warehouse_id = Column(
        UUID(as_uuid=True),
        ForeignKey("warehouses.id"),
        nullable=False,
    )

    total_amount = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    status = Column(
        String(30),
        nullable=False,
        default="draft",
        server_default="draft",
    )

    payment_status = Column(
        String(30),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    retailer = relationship("Retailer")
    warehouse = relationship("Warehouse")

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )

    batch_allocations = relationship(
    "OrderBatchAllocation",
    back_populates="order",
    cascade="all, delete-orphan",
)