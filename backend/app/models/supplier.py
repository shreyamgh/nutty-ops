import uuid
from sqlalchemy import Column, String, Numeric, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from app.database.db import Base


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    business_name = Column(String, nullable=False)
    contact_person = Column(String, nullable=True)

    phone = Column(String, unique=True, nullable=False)
    email = Column(String, nullable=True)

    city = Column(String, nullable=True)
    gst_number = Column(String, nullable=True)

    outstanding_balance = Column(
        Numeric(14, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    payments = relationship(
    "SupplierPayment",
    back_populates="supplier",
    )

    ledger_entries = relationship(
    "SupplierLedger",
    back_populates="supplier",
    )
