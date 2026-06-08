import uuid
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.db import Base
from sqlalchemy import Date


class ProductionBatch(Base):
    __tablename__ = "production_batches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    batch_code = Column(String, unique=True, nullable=False)

    output_product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)

    output_quantity = Column(Integer, nullable=False)

    status = Column(String, default="completed")
    manufactured_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False)
    batch_status = Column(String, default="ACTIVE")
    supervisor_name = Column(String, nullable=True)
    note = Column(String, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    output_product = relationship("Product")
    warehouse = relationship("Warehouse")
    materials = relationship(
        "ProductionBatchMaterial",
        back_populates="batch",
        cascade="all, delete"
    )