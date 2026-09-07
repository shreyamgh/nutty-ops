import uuid

from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Numeric,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.db import Base


class JournalEntryLine(Base):
    __tablename__ = "journal_entry_lines"

    __table_args__ = (
        CheckConstraint(
            "debit_amount >= 0",
            name="ck_journal_line_debit_non_negative",
        ),
        CheckConstraint(
            "credit_amount >= 0",
            name="ck_journal_line_credit_non_negative",
        ),
        CheckConstraint(
            """
            (
                debit_amount > 0
                AND credit_amount = 0
            )
            OR
            (
                credit_amount > 0
                AND debit_amount = 0
            )
            """,
            name="ck_journal_line_single_side",
        ),
    )

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    journal_entry_id = Column(
        UUID(as_uuid=True),
        ForeignKey(
            "journal_entries.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("chart_of_accounts.id"),
        nullable=False,
        index=True,
    )

    debit_amount = Column(
        Numeric(14, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    credit_amount = Column(
        Numeric(14, 2),
        nullable=False,
        default=0,
        server_default="0",
    )

    narration = Column(
        Text,
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    journal_entry = relationship(
        "JournalEntry",
        back_populates="lines",
    )

    account = relationship(
        "ChartOfAccount",
        back_populates="journal_lines",
    )