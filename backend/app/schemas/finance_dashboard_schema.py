from datetime import date
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel


class MetricSummary(BaseModel):
    label: str
    value: Decimal
    formatted_value: str


class TopEntityOutstanding(BaseModel):
    id: str
    name: str
    outstanding_balance: Decimal
    formatted_balance: str


class RecentActivitySummary(BaseModel):
    entry_number: str
    entry_date: date
    source_type: str
    description: Optional[str]
    total_amount: Decimal


class FinanceDashboardResponse(BaseModel):
    as_of_date: date
    # Liquidity & Assets
    cash_and_bank: MetricSummary
    accounts_receivable: MetricSummary
    accounts_payable: MetricSummary
    inventory_valuation: MetricSummary
    total_assets: MetricSummary
    # Performance
    total_revenue: MetricSummary
    total_expenses: MetricSummary
    net_profit: MetricSummary
    # Subledger highlights
    top_debtors: List[TopEntityOutstanding]
    top_creditors: List[TopEntityOutstanding]
    # Audit trail
    recent_journals: List[RecentActivitySummary]
