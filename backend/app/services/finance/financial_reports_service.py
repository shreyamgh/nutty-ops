from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from fastapi import HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_entry_line import JournalEntryLine
from app.schemas.financial_report_schema import (
    BalanceSheetResponse,
    BalanceSheetSection,
    GeneralLedgerDetailResponse,
    LedgerActivityLine,
    ProfitAndLossResponse,
    ReportLine,
    TrialBalanceItem,
    TrialBalanceResponse,
)

MONEY_PRECISION = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


class FinancialReportsService:
    @staticmethod
    def get_trial_balance(
        db: Session,
        as_of_date: Optional[date] = None,
    ) -> TrialBalanceResponse:
        as_of = as_of_date or date.today()

        accounts = (
            db.query(ChartOfAccount)
            .filter(ChartOfAccount.is_active.is_(True))
            .order_by(ChartOfAccount.code.asc())
            .all()
        )

        query = (
            db.query(
                JournalEntryLine.account_id,
                func.coalesce(func.sum(JournalEntryLine.debit_amount), 0).label("total_debit"),
                func.coalesce(func.sum(JournalEntryLine.credit_amount), 0).label("total_credit"),
            )
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(JournalEntry.entry_date <= as_of)
            .group_by(JournalEntryLine.account_id)
            .all()
        )

        line_map = {row.account_id: row for row in query}

        items = []
        sum_net_debit = Decimal("0.00")
        sum_net_credit = Decimal("0.00")

        for acc in accounts:
            row = line_map.get(acc.id)
            tot_debit = money(row.total_debit if row else Decimal("0.00"))
            tot_credit = money(row.total_credit if row else Decimal("0.00"))

            net_debit = Decimal("0.00")
            net_credit = Decimal("0.00")

            if tot_debit >= tot_credit:
                net_debit = money(tot_debit - tot_credit)
            else:
                net_credit = money(tot_credit - tot_debit)

            sum_net_debit += net_debit
            sum_net_credit += net_credit

            items.append(
                TrialBalanceItem(
                    account_code=acc.code,
                    account_name=acc.name,
                    account_type=acc.account_type,
                    normal_balance=acc.normal_balance,
                    total_debit=tot_debit,
                    total_credit=tot_credit,
                    net_debit=net_debit,
                    net_credit=net_credit,
                )
            )

        sum_net_debit = money(sum_net_debit)
        sum_net_credit = money(sum_net_credit)

        return TrialBalanceResponse(
            as_of_date=as_of,
            items=items,
            total_debits=sum_net_debit,
            total_credits=sum_net_credit,
            is_balanced=(sum_net_debit == sum_net_credit),
        )

    @staticmethod
    def get_profit_and_loss(
        db: Session,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> ProfitAndLossResponse:
        as_of = end_date or date.today()

        query = (
            db.query(
                ChartOfAccount.code,
                ChartOfAccount.name,
                ChartOfAccount.account_type,
                func.coalesce(func.sum(JournalEntryLine.debit_amount), 0).label("total_debit"),
                func.coalesce(func.sum(JournalEntryLine.credit_amount), 0).label("total_credit"),
            )
            .join(ChartOfAccount, ChartOfAccount.id == JournalEntryLine.account_id)
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(
                ChartOfAccount.account_type.in_(["REVENUE", "EXPENSE"]),
                JournalEntry.entry_date <= as_of,
            )
        )

        if start_date:
            query = query.filter(JournalEntry.entry_date >= start_date)

        rows = query.group_by(
            ChartOfAccount.id,
            ChartOfAccount.code,
            ChartOfAccount.name,
            ChartOfAccount.account_type,
        ).order_by(ChartOfAccount.code.asc()).all()

        revenue_lines = []
        expense_lines = []
        total_revenue = Decimal("0.00")
        total_expenses = Decimal("0.00")

        for r in rows:
            debit = Decimal(str(r.total_debit))
            credit = Decimal(str(r.total_credit))

            if r.account_type == "REVENUE":
                net = money(credit - debit)
                revenue_lines.append(ReportLine(account_code=r.code, account_name=r.name, amount=net))
                total_revenue += net
            else:
                net = money(debit - credit)
                expense_lines.append(ReportLine(account_code=r.code, account_name=r.name, amount=net))
                total_expenses += net

        total_revenue = money(total_revenue)
        total_expenses = money(total_expenses)
        net_profit = money(total_revenue - total_expenses)

        return ProfitAndLossResponse(
            start_date=start_date,
            end_date=as_of,
            revenue=revenue_lines,
            total_revenue=total_revenue,
            expenses=expense_lines,
            total_expenses=total_expenses,
            net_profit=net_profit,
        )

    @staticmethod
    def get_balance_sheet(
        db: Session,
        as_of_date: Optional[date] = None,
    ) -> BalanceSheetResponse:
        as_of = as_of_date or date.today()

        accounts = (
            db.query(
                ChartOfAccount.code,
                ChartOfAccount.name,
                ChartOfAccount.account_type,
                func.coalesce(func.sum(JournalEntryLine.debit_amount), 0).label("total_debit"),
                func.coalesce(func.sum(JournalEntryLine.credit_amount), 0).label("total_credit"),
            )
            .join(ChartOfAccount, ChartOfAccount.id == JournalEntryLine.account_id)
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(JournalEntry.entry_date <= as_of)
            .group_by(
                ChartOfAccount.id,
                ChartOfAccount.code,
                ChartOfAccount.name,
                ChartOfAccount.account_type,
            )
            .order_by(ChartOfAccount.code.asc())
            .all()
        )

        assets_list = []
        liabilities_list = []
        equity_list = []

        total_assets = Decimal("0.00")
        total_liabilities = Decimal("0.00")
        total_equity = Decimal("0.00")

        total_revenue = Decimal("0.00")
        total_expenses = Decimal("0.00")

        for acc in accounts:
            debit = Decimal(str(acc.total_debit))
            credit = Decimal(str(acc.total_credit))

            if acc.account_type == "ASSET":
                net = money(debit - credit)
                assets_list.append(ReportLine(account_code=acc.code, account_name=acc.name, amount=net))
                total_assets += net

            elif acc.account_type == "LIABILITY":
                net = money(credit - debit)
                liabilities_list.append(ReportLine(account_code=acc.code, account_name=acc.name, amount=net))
                total_liabilities += net

            elif acc.account_type == "EQUITY":
                net = money(credit - debit)
                equity_list.append(ReportLine(account_code=acc.code, account_name=acc.name, amount=net))
                total_equity += net

            elif acc.account_type == "REVENUE":
                total_revenue += money(credit - debit)

            elif acc.account_type == "EXPENSE":
                total_expenses += money(debit - credit)

        total_assets = money(total_assets)
        total_liabilities = money(total_liabilities)
        total_equity = money(total_equity)

        current_period_earnings = money(total_revenue - total_expenses)
        total_equity_and_earnings = money(total_equity + current_period_earnings)
        total_liabilities_and_equity = money(total_liabilities + total_equity_and_earnings)

        return BalanceSheetResponse(
            as_of_date=as_of,
            assets=BalanceSheetSection(items=assets_list, total=total_assets),
            liabilities=BalanceSheetSection(items=liabilities_list, total=total_liabilities),
            equity=BalanceSheetSection(items=equity_list, total=total_equity),
            current_period_earnings=current_period_earnings,
            total_equity_and_earnings=total_equity_and_earnings,
            total_liabilities_and_equity=total_liabilities_and_equity,
            is_balanced=(total_assets == total_liabilities_and_equity),
        )

    @staticmethod
    def get_general_ledger_detail(
        db: Session,
        account_code: str,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
    ) -> GeneralLedgerDetailResponse:
        account = (
            db.query(ChartOfAccount)
            .filter(ChartOfAccount.code == account_code)
            .first()
        )

        if account is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Account code {account_code} not found",
            )

        query = (
            db.query(
                JournalEntry.entry_date,
                JournalEntry.entry_number,
                JournalEntry.source_type,
                JournalEntry.description,
                JournalEntryLine.debit_amount,
                JournalEntryLine.credit_amount,
            )
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(JournalEntryLine.account_id == account.id)
            .order_by(JournalEntry.entry_date.asc(), JournalEntry.created_at.asc())
        )

        if start_date:
            query = query.filter(JournalEntry.entry_date >= start_date)
        if end_date:
            query = query.filter(JournalEntry.entry_date <= end_date)

        rows = query.all()

        lines = []
        running_bal = Decimal("0.00")

        for r in rows:
            debit = money(r.debit_amount)
            credit = money(r.credit_amount)

            if account.normal_balance == "DEBIT":
                running_bal += (debit - credit)
            else:
                running_bal += (credit - debit)

            lines.append(
                LedgerActivityLine(
                    entry_date=r.entry_date,
                    entry_number=r.entry_number,
                    source_type=r.source_type,
                    description=r.description,
                    debit=debit,
                    credit=credit,
                    running_balance=money(running_bal),
                )
            )

        return GeneralLedgerDetailResponse(
            account_code=account.code,
            account_name=account.name,
            account_type=account.account_type,
            normal_balance=account.normal_balance,
            opening_balance=Decimal("0.00"),
            closing_balance=money(running_bal),
            lines=lines,
        )
