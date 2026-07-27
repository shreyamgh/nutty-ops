import uuid

from sqlalchemy import (
    Column,
    ForeignKey,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.db import Base


class BillOfMaterialsItem(Base):
    __tablename__ = "bill_of_materials_items"

    __table_args__ = (
        UniqueConstraint(
            "bom_id",
            "material_product_id",
            name="uq_bom_material_product",
        ),
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    bom_id = Column(
        UUID(as_uuid=True),
        ForeignKey("bills_of_materials.id"),
        nullable=False,
    )

    material_product_id = Column(
        UUID(as_uuid=True),
        ForeignKey("products.id"),
        nullable=False,
    )

    quantity_per_unit = Column(
        Numeric(12, 4),
        nullable=False,
    )

    unit = Column(
        String,
        nullable=False,
        default="unit",
    )

    wastage_percentage = Column(
        Numeric(5, 2),
        nullable=False,
        default=0,
    )

    bom = relationship(
        "BillOfMaterials",
        back_populates="items",
    )

    material_product = relationship(
        "Product",
        foreign_keys=[material_product_id],
    )

    @property
    def material_name(self) -> str | None:
        if self.material_product is None:
            return None

        return self.material_product.name

    @property
    def material_sku(self) -> str | None:
        if self.material_product is None:
            return None

        return self.material_product.sku