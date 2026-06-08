import uuid

from sqlalchemy import Column, String, Date, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.database.db import Base


class RetailVisit(Base):
    __tablename__ = "retail_visits"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)

    retailer_id = Column(
        UUID(as_uuid=True),
        ForeignKey("retailers.id"),
        nullable=False
    )

    sales_rep_id = Column(
        UUID(as_uuid=True),
        ForeignKey("sales_reps.id"),
        nullable=False
    )

    visit_date = Column(Date, nullable=False)

    visit_type = Column(String, nullable=False)

    outcome = Column(String, nullable=False)

    remarks = Column(String, nullable=True)

    follow_up_date = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())