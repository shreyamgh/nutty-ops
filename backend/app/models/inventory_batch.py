import uuid
from sqlalchemy import Column, Integer, Date, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.db import Base


class InventoryBatch(Base):
    __tablename__ = "inventory_batches"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    production_batch_id = Column(UUID(as_uuid=True), ForeignKey("production_batches.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)
    warehouse_id = Column(UUID(as_uuid=True), ForeignKey("warehouses.id"), nullable=False)

    batch_code = Column(String, nullable=False)
    available_quantity = Column(Integer, nullable=False)

    manufactured_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False)

    status = Column(String, default="ACTIVE")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    production_batch = relationship("ProductionBatch")
    product = relationship("Product")
    warehouse = relationship("Warehouse")