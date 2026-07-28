import uuid

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class CustomerPayment(Base):
    __tablename__ = "customer_payments"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    retailer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("retailers.id"),
        nullable=False,
        index=True,
    )

    order_id = Column(
        UUID(as_uuid=True),
        ForeignKey("orders.id"),
        nullable=True,
        index=True,
    )

    payment_method = Column(
        String(30),
        nullable=False,
    )

    reference_number = Column(
        String(100),
        nullable=True,
    )

    amount = Column(
        Numeric(14, 2),
        nullable=False,
    )

    received_by = Column(
        String(100),
        nullable=True,
    )

    remarks = Column(
        Text,
        nullable=True,
    )

    received_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    retailer = relationship("Retailer")

    order = relationship("Order")

    ledger_entry = relationship(
    "CustomerLedger",
    back_populates="payment",
    uselist=False,
)