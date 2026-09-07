from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class FarmerCreate(BaseModel):
    farmer_code: str = Field(min_length=2, max_length=30)
    name: str = Field(min_length=2, max_length=150)
    village: str = Field(min_length=2, max_length=100)
    phone: Optional[str] = None
    bank_account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None


class FarmerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    farmer_code: str
    name: str
    village: str
    phone: Optional[str] = None
    bank_account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    upi_id: Optional[str] = None
    total_procured_kg: Decimal
    total_paid: Decimal
    outstanding_balance: Decimal
    created_at: datetime


class FarmerProcurementCreate(BaseModel):
    receipt_number: str = Field(min_length=2, max_length=50)
    farmer_id: UUID
    warehouse_id: UUID
    product_id: UUID
    procurement_date: date
    gross_weight_kg: Decimal = Field(gt=0)
    bag_count: int = Field(default=1, gt=0)
    moisture_percentage: Decimal = Field(default=Decimal("0.0"), ge=0, le=50)
    deduction_kg: Decimal = Field(default=Decimal("0.0"), ge=0)
    rate_per_kg: Decimal = Field(gt=0)
    quality_grade: str = Field(default="A")


class FarmerProcurementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    receipt_number: str
    farmer_id: UUID
    warehouse_id: UUID
    product_id: UUID
    procurement_date: date
    gross_weight_kg: Decimal
    bag_count: int
    moisture_percentage: Decimal
    deduction_kg: Decimal
    net_weight_kg: Decimal
    rate_per_kg: Decimal
    total_amount: Decimal
    payment_status: str
    quality_grade: str
    created_at: datetime


class FarmerPaymentCreate(BaseModel):
    farmer_id: UUID
    procurement_id: Optional[UUID] = None
    payment_date: date
    amount: Decimal = Field(gt=0)
    payment_method: str = "bank_transfer"
    reference_number: str = Field(min_length=2, max_length=100)
    remarks: Optional[str] = None


class FarmerPaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    farmer_id: UUID
    procurement_id: Optional[UUID] = None
    payment_date: date
    amount: Decimal
    payment_method: str
    reference_number: str
    remarks: Optional[str] = None
    created_at: datetime


class FarmerPassbookResponse(BaseModel):
    farmer: FarmerResponse
    procurements: List[FarmerProcurementResponse]
    payments: List[FarmerPaymentResponse]
