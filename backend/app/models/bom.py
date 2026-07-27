import uuid

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class BillOfMaterials(Base):
    __tablename__ = "bills_of_materials"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    name = Column(
        String,
        nullable=False,
    )

    finished_product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False,
        unique=True,
    )

    version = Column(
        String,
        nullable=False,
        default="1.0",
    )

    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
    )

    notes = Column(
        String,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    finished_product = relationship(
        "Product",
        foreign_keys=[finished_product_id],
    )

    items = relationship(
        "BillOfMaterialsItem",
        back_populates="bom",
        cascade="all, delete-orphan",
        order_by="BillOfMaterialsItem.id",
    )

    @property
    def finished_product_name(self) -> str | None:
        if self.finished_product is None:
            return None

        return self.finished_product.name

    @property
    def finished_product_sku(self) -> str | None:
        if self.finished_product is None:
            return None

        return self.finished_product.sku