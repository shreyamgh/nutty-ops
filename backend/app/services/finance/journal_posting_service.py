from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import func, text
from sqlalchemy.orm import Session
from sqlalchemy import Integer, func, text

from app.models.chart_of_account import ChartOfAccount
from app.models.journal_entry import JournalEntry
from app.models.journal_entry_line import JournalEntryLine
from app.schemas.journal_schema import JournalEntryCreate


class JournalPostingService:

    MONEY_PLACES = Decimal("0.01")

    def __init__(self, db: Session):
        self.db = db

    @classmethod
    def money(cls, value) -> Decimal:
        return Decimal(str(value)).quantize(
            cls.MONEY_PLACES,
            rounding=ROUND_HALF_UP,
        )

    def _next_entry_number(self) -> str:
        # Prevent two simultaneous transactions from generating
        # the same journal-entry number.
        self.db.execute(
            text(
                """
                SELECT pg_advisory_xact_lock(
                    hashtext('nutty_ops_journal_number')
                )
                """
            )
        )

        latest_number = (
            self.db.query(
                func.max(
                    func.cast(
                        func.substring(
                            JournalEntry.entry_number,
                            4,
                        ),
                        Integer,
                    )
                )
            )
            .filter(
                JournalEntry.entry_number.op("~")(
                    r"^JE-[0-9]+$"
                )
            )
            .scalar()
        )

        next_number = (latest_number or 0) + 1

        return f"JE-{next_number:06d}"

    def _validate_balanced(
        self,
        debits: Decimal,
        credits: Decimal,
    ) -> None:
        debits = self.money(debits)
        credits = self.money(credits)

        if debits <= 0:
            raise ValueError(
                "Journal entry total must be greater than zero."
            )

        if debits != credits:
            raise ValueError(
                "Journal entry is not balanced. "
                f"Debits: {debits}, Credits: {credits}."
            )

    def _find_existing_source_entry(
        self,
        source_type: str,
        source_id,
    ):
        if source_id is None:
            return None

        return (
            self.db.query(JournalEntry)
            .filter(
                JournalEntry.source_type == source_type,
                JournalEntry.source_id == source_id,
            )
            .first()
        )

    def post(
        self,
        entry: JournalEntryCreate,
    ) -> JournalEntry:
        existing = self._find_existing_source_entry(
            source_type=entry.source_type,
            source_id=entry.source_id,
        )

        if existing:
            raise ValueError(
                "A journal entry already exists for this source."
            )

        account_codes = {
            line.account_code
            for line in entry.lines
        }

        accounts = (
            self.db.query(ChartOfAccount)
            .filter(
                ChartOfAccount.code.in_(account_codes),
                ChartOfAccount.is_active.is_(True),
            )
            .all()
        )

        account_map = {
            account.code: account
            for account in accounts
        }

        missing_codes = sorted(
            account_codes - set(account_map.keys())
        )

        if missing_codes:
            raise ValueError(
                "Active account(s) not found: "
                + ", ".join(missing_codes)
            )

        total_debits = Decimal("0.00")
        total_credits = Decimal("0.00")
        prepared_lines = []

        for line in entry.lines:
            debit = self.money(line.debit_amount)
            credit = self.money(line.credit_amount)

            has_debit = debit > 0
            has_credit = credit > 0

            if has_debit == has_credit:
                raise ValueError(
                    "Each journal line must contain either a debit "
                    "or a credit amount, but not both."
                )

            total_debits += debit
            total_credits += credit

            prepared_lines.append(
                {
                    "account": account_map[line.account_code],
                    "debit": debit,
                    "credit": credit,
                    "narration": line.narration,
                }
            )

        self._validate_balanced(
            debits=total_debits,
            credits=total_credits,
        )

        journal_entry = JournalEntry(
            entry_number=self._next_entry_number(),
            entry_date=entry.entry_date,
            source_type=entry.source_type,
            source_id=entry.source_id,
            description=entry.description,
            status="POSTED",
        )

        self.db.add(journal_entry)
        self.db.flush()

        for prepared_line in prepared_lines:
            self.db.add(
                JournalEntryLine(
                    journal_entry_id=journal_entry.id,
                    account_id=prepared_line["account"].id,
                    debit_amount=prepared_line["debit"],
                    credit_amount=prepared_line["credit"],
                    narration=prepared_line["narration"],
                )
            )

        self.db.flush()
        self.db.refresh(journal_entry)

        return journal_entry