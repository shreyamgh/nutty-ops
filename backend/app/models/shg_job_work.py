import uuid
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class SHGJobWork(Base):
    __tablename__ = "shg_job_work"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    job_number = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
    )

    shg_id = Column(
        UUID(as_uuid=True),
        ForeignKey("shg_groups.id"),
        nullable=False,
        index=True,
    )

    production_batch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("production_batches.id"),
        nullable=True,
        index=True,
    )

    work_type = Column(
        String(50),
        nullable=False,
        default="PRIMARY_SHELLING",
    )

    units_processed = Column(
        Numeric(10, 2),
        nullable=False,
    )

    unit = Column(
        String(20),
        nullable=False,
        default="kg",
    )

    rate_per_unit = Column(
        Numeric(10, 2),
        nullable=False,
    )

    labor_cost = Column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    date_completed = Column(
        Date,
        nullable=False,
        index=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    shg_group = relationship(
        "SHGGroup",
        back_populates="job_works",
    )

    production_batch = relationship("ProductionBatch")
