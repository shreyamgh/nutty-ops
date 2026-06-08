import uuid
from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database.db import Base


class ProductionBatchMaterial(Base):
    __tablename__ = "production_batch_materials"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    batch_id = Column(UUID(as_uuid=True), ForeignKey("production_batches.id"), nullable=False)
    product_id = Column(UUID(as_uuid=True), ForeignKey("products.id"), nullable=False)

    quantity_used = Column(Integer, nullable=False)

    batch = relationship("ProductionBatch", back_populates="materials")
    product = relationship("Product")