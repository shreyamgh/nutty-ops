from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_entry_line import JournalEntryLine
from app.models.retailer import Retailer
from app.models.supplier import Supplier
from app.schemas.finance_dashboard_schema import (
    FinanceDashboardResponse,
    MetricSummary,
    RecentActivitySummary,
    TopEntityOutstanding,
)

MONEY_PRECISION = Decimal("0.01")


def money(value) -> Decimal:
    return Decimal(str(value or 0)).quantize(
        MONEY_PRECISION,
        rounding=ROUND_HALF_UP,
    )


def fmt(val: Decimal) -> str:
    return f"₹{val:,.2f}"


class FinanceDashboardService:
    @staticmethod
    def get_dashboard_kpis(
        db: Session,
        as_of_date: date | None = None,
    ) -> FinanceDashboardResponse:
        as_of = as_of_date or date.today()

        # 1. Fetch GL balances per account code
        accounts = (
            db.query(
                ChartOfAccount.code,
                ChartOfAccount.account_type,
                func.coalesce(func.sum(JournalEntryLine.debit_amount), 0).label("debit"),
                func.coalesce(func.sum(JournalEntryLine.credit_amount), 0).label("credit"),
            )
            .join(ChartOfAccount, ChartOfAccount.id == JournalEntryLine.account_id)
            .join(JournalEntry, JournalEntry.id == JournalEntryLine.journal_entry_id)
            .filter(JournalEntry.entry_date <= as_of)
            .group_by(ChartOfAccount.code, ChartOfAccount.account_type)
            .all()
        )

        bals = {}
        for acc in accounts:
            deb = money(acc.debit)
            crd = money(acc.credit)
            if acc.account_type in ("ASSET", "EXPENSE"):
                bals[acc.code] = deb - crd
            else:
                bals[acc.code] = crd - deb

        cash_and_bank = money(bals.get("1000", Decimal("0.00")) + bals.get("1010", Decimal("0.00")))
        ar = money(bals.get("1100", Decimal("0.00")))
        inventory = money(bals.get("1200", Decimal("0.00")))
        ap = money(bals.get("2000", Decimal("0.00")))
        total_assets = money(cash_and_bank + ar + inventory)

        revenue = money(bals.get("4000", Decimal("0.00")))
        expenses = money(bals.get("5000", Decimal("0.00")))
        net_profit = money(revenue - expenses)

        # 2. Top Retailers with Outstanding Balance (Receivables subledger)
        retailers = (
            db.query(Retailer)
            .filter(Retailer.outstanding_balance > 0)
            .order_by(Retailer.outstanding_balance.desc())
            .limit(5)
            .all()
        )
        top_debtors = [
            TopEntityOutstanding(
                id=str(r.id),
                name=r.business_name or "Unknown Retailer",
                outstanding_balance=money(r.outstanding_balance),
                formatted_balance=fmt(money(r.outstanding_balance)),
            )
            for r in retailers
        ]

        # 3. Top Suppliers with Outstanding Balance (Payables subledger)
        suppliers = (
            db.query(Supplier)
            .filter(Supplier.outstanding_balance > 0)
            .order_by(Supplier.outstanding_balance.desc())
            .limit(5)
            .all()
        )
        top_creditors = [
            TopEntityOutstanding(
                id=str(s.id),
                name=s.business_name or "Unknown Supplier",
                outstanding_balance=money(s.outstanding_balance),
                formatted_balance=fmt(money(s.outstanding_balance)),
            )
            for s in suppliers
        ]

        # 4. Recent Journal Entries
        recent_je = (
            db.query(
                JournalEntry.entry_number,
                JournalEntry.entry_date,
                JournalEntry.source_type,
                JournalEntry.description,
                func.sum(JournalEntryLine.debit_amount).label("total_amount"),
            )
            .join(JournalEntryLine, JournalEntryLine.journal_entry_id == JournalEntry.id)
            .group_by(JournalEntry.id)
            .order_by(JournalEntry.created_at.desc())
            .limit(5)
            .all()
        )

        recent_journals = [
            RecentActivitySummary(
                entry_number=r.entry_number,
                entry_date=r.entry_date,
                source_type=r.source_type,
                description=r.description,
                total_amount=money(r.total_amount),
            )
            for r in recent_je
        ]

        return FinanceDashboardResponse(
            as_of_date=as_of,
            cash_and_bank=MetricSummary(label="Cash & Bank", value=cash_and_bank, formatted_value=fmt(cash_and_bank)),
            accounts_receivable=MetricSummary(label="Accounts Receivable", value=ar, formatted_value=fmt(ar)),
            accounts_payable=MetricSummary(label="Accounts Payable", value=ap, formatted_value=fmt(ap)),
            inventory_valuation=MetricSummary(label="Inventory Valuation", value=inventory, formatted_value=fmt(inventory)),
            total_assets=MetricSummary(label="Total Assets", value=total_assets, formatted_value=fmt(total_assets)),
            total_revenue=MetricSummary(label="Total Revenue", value=revenue, formatted_value=fmt(revenue)),
            total_expenses=MetricSummary(label="Total Expenses", value=expenses, formatted_value=fmt(expenses)),
            net_profit=MetricSummary(label="Net Profit", value=net_profit, formatted_value=fmt(net_profit)),
            top_debtors=top_debtors,
            top_creditors=top_creditors,
            recent_journals=recent_journals,
        )
