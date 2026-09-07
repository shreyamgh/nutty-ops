from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SHGGroupCreate(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    leader_name: str = Field(min_length=2, max_length=100)
    village: str = Field(min_length=2, max_length=100)
    member_count: int = Field(default=10, gt=0)
    phone: Optional[str] = None
    bank_account_number: Optional[str] = None
    ifsc_code: Optional[str] = None


class SHGGroupResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    leader_name: str
    village: str
    member_count: int
    phone: Optional[str] = None
    bank_account_number: Optional[str] = None
    ifsc_code: Optional[str] = None
    outstanding_payable: Decimal
    total_paid: Decimal
    created_at: datetime


class SHGJobWorkCreate(BaseModel):
    job_number: str = Field(min_length=2, max_length=50)
    shg_id: UUID
    production_batch_id: Optional[UUID] = None
    work_type: str = Field(default="PRIMARY_SHELLING")
    units_processed: Decimal = Field(gt=0)
    unit: str = Field(default="kg")
    rate_per_unit: Decimal = Field(gt=0)
    date_completed: date


class SHGJobWorkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    job_number: str
    shg_id: UUID
    production_batch_id: Optional[UUID] = None
    work_type: str
    units_processed: Decimal
    unit: str
    rate_per_unit: Decimal
    labor_cost: Decimal
    payment_status: str
    date_completed: date
    created_at: datetime


class SHGPaymentCreate(BaseModel):
    shg_id: UUID
    job_work_id: Optional[UUID] = None
    payment_date: date
    amount: Decimal = Field(gt=0)
    payment_method: str = "bank_transfer"
    reference_number: str = Field(min_length=2, max_length=100)
    remarks: Optional[str] = None


class SHGPaymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    shg_id: UUID
    job_work_id: Optional[UUID] = None
    payment_date: date
    amount: Decimal
    payment_method: str
    reference_number: str
    remarks: Optional[str] = None
    created_at: datetime


class SHGGroupDetailResponse(BaseModel):
    group: SHGGroupResponse
    job_works: List[SHGJobWorkResponse]
    payments: List[SHGPaymentResponse]
