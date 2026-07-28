"""add payment id to customer ledger

Revision ID: adcfb322c89c
Revises: 17abd2b5ff6b
Create Date: 2026-07-28 14:10:44.487395

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'adcfb322c89c'
down_revision: Union[str, Sequence[str], None] = '17abd2b5ff6b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "customer_ledger",
        sa.Column(
            "payment_id",
            sa.UUID(),
            nullable=True,
        ),
    )

    op.create_foreign_key(
        "fk_customer_ledger_payment_id",
        "customer_ledger",
        "customer_payments",
        ["payment_id"],
        ["id"],
    )

    op.create_unique_constraint(
        "uq_customer_ledger_payment_id",
        "customer_ledger",
        ["payment_id"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_customer_ledger_payment_id",
        "customer_ledger",
        type_="unique",
    )

    op.drop_constraint(
        "fk_customer_ledger_payment_id",
        "customer_ledger",
        type_="foreignkey",
    )

    op.drop_column(
        "customer_ledger",
        "payment_id",
    )
