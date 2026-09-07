from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class JournalLineCreate(BaseModel):
    account_code: str = Field(min_length=1, max_length=20)
    debit_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    credit_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    narration: str | None = None


class JournalEntryCreate(BaseModel):
    entry_date: date
    source_type: str = Field(min_length=1, max_length=50)
    source_id: UUID | None = None
    description: str = Field(min_length=1)
    lines: list[JournalLineCreate] = Field(min_length=2)


class JournalLineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    account_id: UUID
    debit_amount: Decimal
    credit_amount: Decimal
    narration: str | None


class JournalEntryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    entry_number: str
    entry_date: date
    source_type: str
    source_id: UUID | None
    description: str
    status: str
    created_at: datetime
    lines: list[JournalLineResponse]