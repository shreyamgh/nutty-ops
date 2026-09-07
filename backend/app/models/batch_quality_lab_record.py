import uuid
from sqlalchemy import (
    Boolean,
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


class BatchQualityLabRecord(Base):
    __tablename__ = "batch_quality_lab_records"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    production_batch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("production_batches.id"),
        unique=True,
        nullable=False,
        index=True,
    )

    lab_name = Column(
        String(150),
        nullable=False,
    )

    certificate_number = Column(
        String(100),
        nullable=False,
        unique=True,
        index=True,
    )

    test_date = Column(
        Date,
        nullable=False,
        index=True,
    )

    aflatoxin_b1_ppb = Column(
        Numeric(6, 2),
        nullable=False,
        default=0.0,
    )

    total_aflatoxin_ppb = Column(
        Numeric(6, 2),
        nullable=False,
        default=0.0,
    )

    protein_percentage = Column(
        Numeric(5, 2),
        nullable=False,
        default=25.0,
    )

    moisture_percentage = Column(
        Numeric(5, 2),
        nullable=False,
        default=1.5,
    )

    palm_oil_detected = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    artificial_preservatives_detected = Column(
        Boolean,
        nullable=False,
        default=False,
    )

    test_status = Column(
        String(20),
        nullable=False,
        default="PASSED",
        index=True,
    )

    lab_report_url = Column(
        String(500),
        nullable=True,
    )

    notes = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    production_batch = relationship("ProductionBatch")
