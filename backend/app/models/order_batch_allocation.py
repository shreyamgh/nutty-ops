import uuid
from sqlalchemy import Column, Integer, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class OrderBatchAllocation(Base):
    __tablename__ = "order_batch_allocations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False)

    inventory_batch_id = Column(
        UUID(as_uuid=True),
        ForeignKey("inventory_batches.id"),
        nullable=False
    )

    allocated_quantity = Column(Integer, nullable=False)

    inventory_batch = relationship("InventoryBatch")