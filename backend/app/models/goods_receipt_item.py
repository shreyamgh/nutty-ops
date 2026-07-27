import uuid

from sqlalchemy import Column, ForeignKey, Integer, Numeric
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class GoodsReceiptItem(Base):
    __tablename__ = "goods_receipt_items"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    goods_receipt_id = Column(
        UUID(as_uuid=True),
        ForeignKey("goods_receipts.id"),
        nullable=False,
    )

    purchase_order_item_id = Column(
        UUID(as_uuid=True),
        ForeignKey("purchase_order_items.id"),
        nullable=False,
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False,
    )

    received_quantity = Column(
        Integer,
        nullable=False,
    )

    accepted_quantity = Column(
        Integer,
        nullable=False,
    )

    rejected_quantity = Column(
        Integer,
        nullable=False,
        default=0,
    )

    unit_cost = Column(
        Numeric(12, 2),
        nullable=False,
    )

    line_total = Column(
        Numeric(12, 2),
        nullable=False,
    )

    goods_receipt = relationship(
        "GoodsReceipt",
        back_populates="items",
    )

    product = relationship("Product")
    purchase_order_item = relationship("PurchaseOrderItem")