from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class BatchQualityLabRecordCreate(BaseModel):
    production_batch_id: UUID
    lab_name: str = Field(min_length=2, max_length=150)
    certificate_number: str = Field(min_length=2, max_length=100)
    test_date: date
    aflatoxin_b1_ppb: Decimal = Field(default=Decimal("0.0"), ge=0)
    total_aflatoxin_ppb: Decimal = Field(default=Decimal("0.0"), ge=0)
    protein_percentage: Decimal = Field(default=Decimal("25.0"), ge=0)
    moisture_percentage: Decimal = Field(default=Decimal("1.5"), ge=0)
    palm_oil_detected: bool = False
    artificial_preservatives_detected: bool = False
    test_status: str = Field(default="PASSED")
    lab_report_url: Optional[str] = None
    notes: Optional[str] = None


class BatchQualityLabRecordResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    production_batch_id: UUID
    lab_name: str
    certificate_number: str
    test_date: date
    aflatoxin_b1_ppb: Decimal
    total_aflatoxin_ppb: Decimal
    protein_percentage: Decimal
    moisture_percentage: Decimal
    palm_oil_detected: bool
    artificial_preservatives_detected: bool
    test_status: str
    lab_report_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime


class PublicTraceabilityResponse(BaseModel):
    batch_code: str
    product_name: str
    product_sku: str
    product_type: str
    warehouse_location: str
    manufactured_date: date
    expiry_date: date
    status: str
    origin_story: str
    processing_community: str
    is_lab_certified: bool
    lab_name: Optional[str] = None
    certificate_number: Optional[str] = None
    test_date: Optional[date] = None
    aflatoxin_status: str
    protein_content: str
    clean_label_verified: bool
    lab_report_url: Optional[str] = None
