from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel


class TrialBalanceItem(BaseModel):
    account_code: str
    account_name: str
    account_type: str
    normal_balance: str
    total_debit: Decimal
    total_credit: Decimal
    net_debit: Decimal
    net_credit: Decimal


class TrialBalanceResponse(BaseModel):
    as_of_date: date
    items: List[TrialBalanceItem]
    total_debits: Decimal
    total_credits: Decimal
    is_balanced: bool


class ReportLine(BaseModel):
    account_code: str
    account_name: str
    amount: Decimal


class ProfitAndLossResponse(BaseModel):
    start_date: Optional[date] = None
    end_date: date
    revenue: List[ReportLine]
    total_revenue: Decimal
    expenses: List[ReportLine]
    total_expenses: Decimal
    net_profit: Decimal


class BalanceSheetSection(BaseModel):
    items: List[ReportLine]
    total: Decimal


class BalanceSheetResponse(BaseModel):
    as_of_date: date
    assets: BalanceSheetSection
    liabilities: BalanceSheetSection
    equity: BalanceSheetSection
    current_period_earnings: Decimal
    total_equity_and_earnings: Decimal
    total_liabilities_and_equity: Decimal
    is_balanced: bool


class LedgerActivityLine(BaseModel):
    entry_date: date
    entry_number: str
    source_type: str
    description: Optional[str] = None
    debit: Decimal
    credit: Decimal
    running_balance: Decimal


class GeneralLedgerDetailResponse(BaseModel):
    account_code: str
    account_name: str
    account_type: str
    normal_balance: str
    opening_balance: Decimal
    closing_balance: Decimal
    lines: List[LedgerActivityLine]
