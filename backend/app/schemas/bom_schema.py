from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BOMItemCreate(BaseModel):
    material_product_id: UUID

    quantity_per_unit: Decimal = Field(
        gt=0,
        description="Material quantity required per finished unit",
    )

    unit: str = Field(
        default="unit",
        min_length=1,
        max_length=50,
    )

    wastage_percentage: Decimal = Field(
        default=0,
        ge=0,
        le=100,
    )


class BOMCreate(BaseModel):
    name: str = Field(
        min_length=1,
        max_length=255,
    )

    finished_product_id: UUID

    version: str = Field(
        default="1.0",
        min_length=1,
        max_length=50,
    )

    notes: str | None = None

    items: list[BOMItemCreate]

    @model_validator(mode="after")
    def validate_items(self):
        if not self.items:
            raise ValueError(
                "BOM must contain at least one material"
            )

        material_ids = [
            item.material_product_id
            for item in self.items
        ]

        if len(material_ids) != len(set(material_ids)):
            raise ValueError(
                "The same raw material cannot appear twice"
            )

        if self.finished_product_id in material_ids:
            raise ValueError(
                "Finished product cannot be its own raw material"
            )

        return self


class BOMItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    material_product_id: UUID

    material_name: str | None = None
    material_sku: str | None = None

    quantity_per_unit: Decimal
    unit: str
    wastage_percentage: Decimal


class BOMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str

    finished_product_id: UUID
    finished_product_name: str | None = None
    finished_product_sku: str | None = None

    version: str
    is_active: bool
    notes: str | None

    created_at: datetime
    updated_at: datetime

    items: list[BOMItemResponse]


class MaterialRequirementResponse(BaseModel):
    material_product_id: UUID
    material_name: str
    material_sku: str

    quantity_per_unit: Decimal
    wastage_percentage: Decimal
    planned_output_quantity: Decimal
    base_required_quantity: Decimal
    wastage_quantity: Decimal
    total_required_quantity: Decimal

    unit: str