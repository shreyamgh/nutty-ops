from pathlib import Path
import sys

# Allow running the script from the backend directory
sys.path.append(str(Path(__file__).resolve().parents[1]))

from app.database.db import SessionLocal
import importlib
import pkgutil
import app.models

# Load every model so SQLAlchemy can resolve relationships
for module_info in pkgutil.iter_modules(app.models.__path__):
    importlib.import_module(
        f"app.models.{module_info.name}"
    )
from app.models.chart_of_account import ChartOfAccount
from app.core.constants.chart_of_accounts import (
    AccountCode,
    AccountType,
    NormalBalance,
)


ACCOUNTS = [
    {
        "code": AccountCode.CASH,
        "name": "Cash",
        "account_type": AccountType.ASSET,
        "normal_balance": NormalBalance.DEBIT,
    },
    {
        "code": AccountCode.BANK,
        "name": "Bank",
        "account_type": AccountType.ASSET,
        "normal_balance": NormalBalance.DEBIT,
    },
    {
        "code": AccountCode.ACCOUNTS_RECEIVABLE,
        "name": "Accounts Receivable",
        "account_type": AccountType.ASSET,
        "normal_balance": NormalBalance.DEBIT,
    },
    {
        "code": AccountCode.INVENTORY,
        "name": "Inventory",
        "account_type": AccountType.ASSET,
        "normal_balance": NormalBalance.DEBIT,
    },
    {
        "code": AccountCode.ACCOUNTS_PAYABLE,
        "name": "Accounts Payable",
        "account_type": AccountType.LIABILITY,
        "normal_balance": NormalBalance.CREDIT,
    },
    {
        "code": AccountCode.OWNERS_EQUITY,
        "name": "Owner's Equity",
        "account_type": AccountType.EQUITY,
        "normal_balance": NormalBalance.CREDIT,
    },
    {
        "code": AccountCode.SALES_REVENUE,
        "name": "Sales Revenue",
        "account_type": AccountType.REVENUE,
        "normal_balance": NormalBalance.CREDIT,
    },
    {
        "code": AccountCode.COST_OF_GOODS_SOLD,
        "name": "Cost of Goods Sold",
        "account_type": AccountType.EXPENSE,
        "normal_balance": NormalBalance.DEBIT,
    },
]


def seed_chart_of_accounts():
    db = SessionLocal()

    try:
        created = 0

        for account in ACCOUNTS:

            exists = (
                db.query(ChartOfAccount)
                .filter(
                    ChartOfAccount.code == account["code"]
                )
                .first()
            )

            if exists:
                continue

            db.add(
                ChartOfAccount(
                    code=account["code"],
                    name=account["name"],
                    account_type=account["account_type"],
                    normal_balance=account["normal_balance"],
                )
            )

            created += 1

        db.commit()

        print(f"✓ Seed completed. {created} account(s) inserted.")

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


if __name__ == "__main__":
    seed_chart_of_accounts()