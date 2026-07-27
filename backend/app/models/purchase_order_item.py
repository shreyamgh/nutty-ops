import uuid

from sqlalchemy import Column, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class PurchaseOrderItem(Base):
    __tablename__ = "purchase_order_items"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    purchase_order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("purchase_orders.id"),
        nullable=False,
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False,
    )

    quantity = Column(
        Integer,
        nullable=False,
    )

    unit_cost = Column(
        Numeric(12, 2),
        nullable=False,
    )

    tax_rate = Column(
        Numeric(5, 2),
        nullable=False,
        default=0,
    )

    line_subtotal = Column(
        Numeric(12, 2),
        nullable=False,
    )

    tax_amount = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
    )

    line_total = Column(
        Numeric(12, 2),
        nullable=False,
    )

    purchase_order = relationship(
        "PurchaseOrder",
        back_populates="items",
    )

    product = relationship("Product")