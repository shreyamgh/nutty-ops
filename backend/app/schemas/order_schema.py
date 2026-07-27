from datetime import datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class OrderItemCreate(BaseModel):
    product_id: UUID
    quantity: int = Field(gt=0)


class OrderCreate(BaseModel):
    order_number: str = Field(
        min_length=2,
        max_length=50,
    )

    retailer_id: UUID
    warehouse_id: UUID

    items: list[OrderItemCreate] = Field(
        min_length=1,
    )

    @field_validator("order_number")
    @classmethod
    def normalize_order_number(
        cls,
        value: str,
    ) -> str:
        cleaned_value = value.strip().upper()

        if not cleaned_value:
            raise ValueError("Order number is required")

        return cleaned_value

    @model_validator(mode="after")
    def validate_unique_products(self):
        product_ids = [
            item.product_id
            for item in self.items
        ]

        if len(product_ids) != len(set(product_ids)):
            raise ValueError(
                "The same product cannot appear more than once "
                "in a sales order"
            )

        return self


class OrderItemResponse(BaseModel):
    id: UUID
    product_id: UUID

    quantity: int
    unit_price: Decimal
    line_total: Decimal

    model_config = ConfigDict(from_attributes=True)


class OrderBatchAllocationResponse(BaseModel):
    id: UUID
    inventory_batch_id: UUID
    allocated_quantity: int
    dispatched_quantity: int
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)



class OrderDispatchItem(BaseModel):
    allocation_id: UUID
    quantity: int = Field(gt=0)


class OrderDispatchRequest(BaseModel):
    items: list[OrderDispatchItem] = Field(
        min_length=1,
    )

    @model_validator(mode="after")
    def validate_unique_allocations(self):
        allocation_ids = [
            item.allocation_id
            for item in self.items
        ]

        if len(allocation_ids) != len(set(allocation_ids)):
            raise ValueError(
                "The same allocation cannot appear more than once"
            )

        return self
    


class OrderResponse(BaseModel):
    id: UUID
    order_number: str

    retailer_id: UUID
    warehouse_id: UUID

    total_amount: Decimal
    status: str
    payment_status: str

    created_at: datetime

    items: list[OrderItemResponse]

    batch_allocations: list[OrderBatchAllocationResponse] = []

    model_config = ConfigDict(from_attributes=True)
    

class OrderReservationResponse(BaseModel):
    message: str
    order_id: UUID
    order_number: str
    status: str
    total_allocated_quantity: int
    allocations: list[OrderBatchAllocationResponse]

    


class OrderStatusResponse(BaseModel):
    message: str
    order_id: UUID
    order_number: str
    status: str