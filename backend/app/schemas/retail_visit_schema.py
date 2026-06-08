from pydantic import BaseModel
from uuid import UUID
from datetime import date, datetime


class RetailVisitCreate(BaseModel):
    retailer_id: UUID
    sales_rep_id: UUID

    visit_date: date

    visit_type: str
    outcome: str

    remarks: str | None = None
    follow_up_date: date | None = None


class RetailVisitResponse(BaseModel):
    id: UUID

    retailer_id: UUID
    sales_rep_id: UUID

    visit_date: date

    visit_type: str
    outcome: str

    remarks: str | None = None
    follow_up_date: date | None = None

    created_at: datetime

    class Config:
        from_attributes = True