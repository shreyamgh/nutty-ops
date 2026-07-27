from datetime import datetime
from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, model_validator


ProductType = Literal[
    "RAW_MATERIAL",
    "FINISHED_GOOD",
    "PACKAGING",
    "SEMI_FINISHED",
]


class ProductCreate(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    sku: str = Field(min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=100)

    product_type: ProductType = "FINISHED_GOOD"

    price: Decimal = Field(ge=0)
    stock_quantity: int = Field(default=0, ge=0)
    reorder_level: int = Field(default=10, ge=0)

    @model_validator(mode="after")
    def normalize_fields(self):
        self.name = self.name.strip()
        self.sku = self.sku.strip().upper()

        if self.category is not None:
            self.category = self.category.strip() or None

        return self


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    sku: str | None = Field(default=None, min_length=1, max_length=100)
    category: str | None = Field(default=None, max_length=100)

    product_type: ProductType | None = None

    price: Decimal | None = Field(default=None, ge=0)
    reorder_level: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def normalize_fields(self):
        if self.name is not None:
            self.name = self.name.strip()

        if self.sku is not None:
            self.sku = self.sku.strip().upper()

        if self.category is not None:
            self.category = self.category.strip() or None

        return self


class ProductResponse(BaseModel):
    id: UUID
    name: str
    sku: str
    category: str | None
    product_type: ProductType
    price: Decimal
    stock_quantity: int
    reorder_level: int
    created_at: datetime

    class Config:
        from_attributes = True


class ProductStockUpdate(BaseModel):
    new_stock_quantity: int = Field(ge=0)


class ProductStockUpdateResponse(BaseModel):
    message: str
    product_id: UUID
    name: str
    stock_quantity: int
    reorder_level: int
    is_low_stock: bool