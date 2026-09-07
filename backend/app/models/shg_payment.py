import uuid
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class SHGPayment(Base):
    __tablename__ = "shg_payments"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    shg_id = Column(
        UUID(as_uuid=True),
        ForeignKey("shg_groups.id"),
        nullable=False,
        index=True,
    )

    job_work_id = Column(
        UUID(as_uuid=True),
        ForeignKey("shg_job_work.id"),
        nullable=True,
    )

    payment_date = Column(
        Date,
        nullable=False,
        index=True,
    )

    amount = Column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_method = Column(
        String(30),
        nullable=False,
        default="bank_transfer",
    )

    reference_number = Column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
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

    shg_group = relationship(
        "SHGGroup",
        back_populates="payments",
    )

    job_work = relationship("SHGJobWork")
