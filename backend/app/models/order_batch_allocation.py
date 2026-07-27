import uuid

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class OrderBatchAllocation(Base):
    __tablename__ = "order_batch_allocations"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id"),
        nullable=False,
    )

    inventory_batch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("inventory_batches.id"),
        nullable=False,
    )

    allocated_quantity = Column(
        Integer,
        nullable=False,
    )

    dispatched_quantity = Column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
    )

    status = Column(
        String(30),
        nullable=False,
        default="reserved",
        server_default="reserved",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    order = relationship(
        "Order",
        back_populates="batch_allocations",
    )

    inventory_batch = relationship("InventoryBatch")

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "inventory_batch_id",
            name="uq_order_inventory_batch_allocation",
        ),
    )