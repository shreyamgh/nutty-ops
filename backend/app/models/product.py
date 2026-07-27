import uuid

from sqlalchemy import Column, DateTime, Integer, Numeric, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func

from app.database.db import Base


class Product(Base):
    __tablename__ = "products"

    PRODUCT_TYPES = (
        "RAW_MATERIAL",
        "FINISHED_GOOD",
        "PACKAGING",
        "SEMI_FINISHED",
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name = Column(
        String,
        nullable=False,
    )

    sku = Column(
        String,
        unique=True,
        nullable=False,
    )

    category = Column(
        String,
        nullable=True,
    )

    product_type = Column(
        String,
        nullable=False,
        default="FINISHED_GOOD",
        server_default="FINISHED_GOOD",
    )

    price = Column(
        Numeric(10, 2),
        nullable=False,
    )

    stock_quantity = Column(
        Integer,
        default=0,
    )

    reorder_level = Column(
        Integer,
        default=10,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )