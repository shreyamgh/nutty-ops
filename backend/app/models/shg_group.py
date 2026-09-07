import uuid
from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class SHGGroup(Base):
    __tablename__ = "shg_groups"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name = Column(
        String(150),
        nullable=False,
        unique=True,
        index=True,
    )

    leader_name = Column(
        String(100),
        nullable=False,
    )

    village = Column(
        String(100),
        nullable=False,
        index=True,
    )

    member_count = Column(
        Integer,
        nullable=False,
        default=10,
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

    outstanding_payable = Column(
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

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    job_works = relationship(
        "SHGJobWork",
        back_populates="shg_group",
        cascade="all, delete-orphan",
    )

    payments = relationship(
        "SHGPayment",
        back_populates="shg_group",
        cascade="all, delete-orphan",
    )
