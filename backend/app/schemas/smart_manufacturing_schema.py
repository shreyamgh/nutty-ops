from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, Field


class ProductionPlanRequest(BaseModel):
    output_product_id: UUID
    warehouse_id: UUID

    planned_output_quantity: int = Field(
        gt=0,
        description="Number of finished units planned for production",
    )


class ProductionMaterialPlan(BaseModel):
    material_product_id: UUID
    material_name: str
    material_sku: str
    product_type: str

    unit: str
    quantity_per_unit: Decimal
    wastage_percentage: Decimal

    base_required_quantity: Decimal
    wastage_quantity: Decimal
    total_required_quantity: Decimal

    available_quantity: Decimal
    shortage_quantity: Decimal
    stock_after_production: Decimal

    has_sufficient_stock: bool


class ProductionPlanResponse(BaseModel):
    bom_id: UUID
    bom_name: str
    bom_version: str

    output_product_id: UUID
    output_product_name: str
    output_product_sku: str

    warehouse_id: UUID
    planned_output_quantity: int

    can_produce: bool
    maximum_producible_quantity: int

    shortage_count: int
    materials: list[ProductionMaterialPlan]