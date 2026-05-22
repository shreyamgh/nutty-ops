import uuid
from sqlalchemy import Column, Numeric, DateTime, String, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database.db import Base


class Order(Base):
    __tablename__ = "orders"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    retailer_id = Column(UUID(as_uuid=True), ForeignKey("retailers.id"), nullable=False)

    total_amount = Column(Numeric(10, 2), default=0)
    status = Column(String, default="pending")
    payment_status = Column(String, default="pending")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    retailer = relationship("Retailer")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete")