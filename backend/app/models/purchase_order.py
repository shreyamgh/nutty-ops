import uuid

from sqlalchemy import Column, Date, DateTime, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class PurchaseOrder(Base):
    __tablename__ = "purchase_orders"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    po_number = Column(
        String,
        unique=True,
        nullable=False,
    )

    supplier_id = Column(
        UUID(as_uuid=True),
        ForeignKey("suppliers.id"),
        nullable=False,
    )

    warehouse_id = Column(
        UUID(as_uuid=True),
        ForeignKey("warehouses.id"),
        nullable=False,
    )

    order_date = Column(
        Date,
        nullable=False,
    )

    expected_delivery_date = Column(
        Date,
        nullable=True,
    )

    status = Column(
        String,
        nullable=False,
        default="draft",
    )

    subtotal = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
    )

    tax_amount = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
    )

    total_amount = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
    )

    payment_status = Column(
        String,
        nullable=False,
        default="pending",
    )

    notes = Column(
        String,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    supplier = relationship("Supplier")
    warehouse = relationship("Warehouse")

    items = relationship(
        "PurchaseOrderItem",
        back_populates="purchase_order",
        cascade="all, delete-orphan",
    )