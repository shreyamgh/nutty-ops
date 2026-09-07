from decimal import Decimal
import uuid

from sqlalchemy import Column, Date, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class SupplierPayment(Base):
    __tablename__ = "supplier_payments"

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

    payment_date = Column(
        Date,
        nullable=False,
    )

    amount = Column(
        Numeric(14, 2),
        nullable=False,
        default=Decimal("0.00"),
    )

    payment_method = Column(
        String(50),
        nullable=False,
    )

    reference_number = Column(
        String(100),
        nullable=True,
        unique=True,
    )

    remarks = Column(
        Text,
        nullable=True,
    )

    supplier = relationship(
        "Supplier",
        back_populates="payments",
    )

    ledger_entry = relationship(
        "SupplierLedger",
        back_populates="payment",
        uselist=False,
    )