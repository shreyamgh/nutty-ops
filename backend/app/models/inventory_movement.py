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


class InventoryMovement(Base):
    __tablename__ = "inventory_movements"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False,
    )

    warehouse_id = Column(
        UUID(as_uuid=True),
        ForeignKey("warehouses.id"),
        nullable=True,
    )

    change_quantity = Column(
        Numeric(14, 4),
        nullable=False,
    )

    movement_type = Column(
        String,
        nullable=False,
    )

    reference_type = Column(
        String,
        nullable=True,
    )

    reference_id = Column(
        String,
        nullable=True,
    )

    note = Column(
        String,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    product = relationship("Product")
    warehouse = relationship("Warehouse")