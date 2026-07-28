from sqlalchemy import UniqueConstraint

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


class CustomerLedger(Base):
    __tablename__ = "customer_ledger"

    __table_args__ = (
        UniqueConstraint(
            "order_id",
            "entry_type",
            name="uq_customer_ledger_order_entry_type",
        ),
    )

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

    payment_id = Column(
        UUID(as_uuid=True),
        ForeignKey("customer_payments.id"),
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

    retailer = relationship("Retailer")

    order = relationship("Order")

    payment = relationship(
    "CustomerPayment",
    back_populates="ledger_entry",
)