import uuid
from sqlalchemy import (
    Column,
    DateTime,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class Farmer(Base):
    __tablename__ = "farmers"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    farmer_code = Column(
        String(30),
        nullable=False,
        unique=True,
        index=True,
    )

    name = Column(
        String(150),
        nullable=False,
    )

    village = Column(
        String(100),
        nullable=False,
        index=True,
    )

    phone = Column(
        String(20),
        nullable=True,
        index=True,
    )

    bank_account_number = Column(
        String(50),
        nullable=True,
    )

    ifsc_code = Column(
        String(20),
        nullable=True,
    )

    upi_id = Column(
        String(100),
        nullable=True,
    )

    total_procured_kg = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    total_paid = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    outstanding_balance = Column(
        Numeric(12, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    procurements = relationship(
        "FarmerProcurement",
        back_populates="farmer",
        cascade="all, delete-orphan",
    )

    payments = relationship(
        "FarmerPayment",
        back_populates="farmer",
        cascade="all, delete-orphan",
    )
