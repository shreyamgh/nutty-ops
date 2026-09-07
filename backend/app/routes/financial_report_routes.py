from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.financial_report_schema import (
    BalanceSheetResponse,
    GeneralLedgerDetailResponse,
    ProfitAndLossResponse,
    TrialBalanceResponse,
)
from app.services.finance.financial_reports_service import (
    FinancialReportsService,
)

router = APIRouter(
    prefix="/finance/reports",
    tags=["Finance - Reports"],
)


@router.get(
    "/trial-balance",
    response_model=TrialBalanceResponse,
    summary="Get Trial Balance",
)
def get_trial_balance(
    as_of_date: Optional[date] = Query(None, description="As of date (default: today)"),
    db: Session = Depends(get_db),
):
    return FinancialReportsService.get_trial_balance(db=db, as_of_date=as_of_date)


@router.get(
    "/profit-and-loss",
    response_model=ProfitAndLossResponse,
    summary="Get Profit and Loss Statement",
)
def get_profit_and_loss(
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date (default: today)"),
    db: Session = Depends(get_db),
):
    return FinancialReportsService.get_profit_and_loss(
        db=db,
        start_date=start_date,
        end_date=end_date,
    )


@router.get(
    "/balance-sheet",
    response_model=BalanceSheetResponse,
    summary="Get Balance Sheet",
)
def get_balance_sheet(
    as_of_date: Optional[date] = Query(None, description="As of date (default: today)"),
    db: Session = Depends(get_db),
):
    return FinancialReportsService.get_balance_sheet(db=db, as_of_date=as_of_date)


@router.get(
    "/general-ledger/{account_code}",
    response_model=GeneralLedgerDetailResponse,
    summary="Get General Ledger Detail for an Account",
)
def get_general_ledger_detail(
    account_code: str,
    start_date: Optional[date] = Query(None, description="Start date"),
    end_date: Optional[date] = Query(None, description="End date"),
    db: Session = Depends(get_db),
):
    return FinancialReportsService.get_general_ledger_detail(
        db=db,
        account_code=account_code,
        start_date=start_date,
        end_date=end_date,
    )


from app.schemas.finance_dashboard_schema import (
    FinanceDashboardResponse,
)
from app.services.finance.finance_dashboard_service import (
    FinanceDashboardService,
)


@router.get(
    "/dashboard",
    response_model=FinanceDashboardResponse,
    summary="Get Executive Finance Dashboard KPIs",
)
def get_finance_dashboard(
    as_of_date: Optional[date] = Query(None, description="As of date (default: today)"),
    db: Session = Depends(get_db),
):
    return FinanceDashboardService.get_dashboard_kpis(db=db, as_of_date=as_of_date)
