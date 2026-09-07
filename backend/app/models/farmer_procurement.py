import uuid
from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class FarmerProcurement(Base):
    __tablename__ = "farmer_procurements"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    receipt_number = Column(
        String(50),
        nullable=False,
        unique=True,
        index=True,
    )

    farmer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("farmers.id"),
        nullable=False,
        index=True,
    )

    warehouse_id = Column(
        UUID(as_uuid=True),
        ForeignKey("warehouses.id"),
        nullable=False,
    )

    product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False,
    )

    procurement_date = Column(
        Date,
        nullable=False,
        index=True,
    )

    gross_weight_kg = Column(
        Numeric(10, 2),
        nullable=False,
    )

    bag_count = Column(
        Integer,
        nullable=False,
        default=1,
    )

    moisture_percentage = Column(
        Numeric(5, 2),
        nullable=False,
        default=0,
    )

    deduction_kg = Column(
        Numeric(10, 2),
        nullable=False,
        default=0,
    )

    net_weight_kg = Column(
        Numeric(10, 2),
        nullable=False,
    )

    rate_per_kg = Column(
        Numeric(10, 2),
        nullable=False,
    )

    total_amount = Column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_status = Column(
        String(20),
        nullable=False,
        default="pending",
        server_default="pending",
    )

    quality_grade = Column(
        String(20),
        nullable=False,
        default="A",
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    farmer = relationship(
        "Farmer",
        back_populates="procurements",
    )

    warehouse = relationship("Warehouse")
    product = relationship("Product")
