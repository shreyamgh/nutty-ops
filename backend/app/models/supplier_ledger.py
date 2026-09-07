import uuid

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class SupplierLedger(Base):
    __tablename__ = "supplier_ledger"

    __table_args__ = (
        UniqueConstraint(
            "goods_receipt_id",
            "entry_type",
            name="uq_supplier_ledger_grn_entry_type",
        ),
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    supplier_id = Column(
        UUID(as_uuid=True),
        ForeignKey("suppliers.id"),
        nullable=False,
        index=True,
    )

    purchase_order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("purchase_orders.id"),
        nullable=True,
        index=True,
    )

    goods_receipt_id = Column(
        UUID(as_uuid=True),
        ForeignKey("goods_receipts.id"),
        nullable=True,
        index=True,
    )

    payment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("supplier_payments.id"),
        nullable=True,
        unique=True,
        index=True,
    )

    entry_type = Column(
        String(30),
        nullable=False,
    )

    amount = Column(
        Numeric(14, 2),
        nullable=False,
    )

    balance_after = Column(
        Numeric(14, 2),
        nullable=False,
    )

    remarks = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    supplier = relationship(
        "Supplier",
        back_populates="ledger_entries",
    )    
    purchase_order = relationship("PurchaseOrder")
    goods_receipt = relationship("GoodsReceipt")

    payment = relationship(
    "SupplierPayment",
    back_populates="ledger_entry",
    )