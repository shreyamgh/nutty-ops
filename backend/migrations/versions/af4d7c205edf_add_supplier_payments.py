"""add supplier payments

Revision ID: af4d7c205edf
Revises: c5b95aaa2bf8
Create Date: 2026-07-28 23:25:33.554462

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'af4d7c205edf'
down_revision: Union[str, Sequence[str], None] = 'c5b95aaa2bf8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create supplier payments and link payments to supplier ledger."""

    op.create_table(
        "supplier_payments",
        sa.Column(
            "id",
            sa.UUID(),
            nullable=False,
        ),
        sa.Column(
            "supplier_id",
            sa.UUID(),
            nullable=False,
        ),
        sa.Column(
            "payment_date",
            sa.Date(),
            nullable=False,
        ),
        sa.Column(
            "amount",
            sa.Numeric(precision=14, scale=2),
            nullable=False,
        ),
        sa.Column(
            "payment_method",
            sa.String(length=50),
            nullable=False,
        ),
        sa.Column(
            "reference_number",
            sa.String(length=100),
            nullable=True,
        ),
        sa.Column(
            "remarks",
            sa.Text(),
            nullable=True,
        ),
        sa.ForeignKeyConstraint(
            ["supplier_id"],
            ["suppliers.id"],
            name="fk_supplier_payments_supplier_id",
        ),
        sa.PrimaryKeyConstraint(
            "id",
            name="pk_supplier_payments",
        ),
        sa.UniqueConstraint(
            "reference_number",
            name="uq_supplier_payments_reference_number",
        ),
    )

    op.create_index(
        "ix_supplier_payments_supplier_id",
        "supplier_payments",
        ["supplier_id"],
        unique=False,
    )

    op.create_foreign_key(
        "fk_supplier_ledger_payment_id",
        "supplier_ledger",
        "supplier_payments",
        ["payment_id"],
        ["id"],
    )


def downgrade() -> None:
    """Remove supplier payments and its supplier-ledger link."""

    op.drop_constraint(
        "fk_supplier_ledger_payment_id",
        "supplier_ledger",
        type_="foreignkey",
    )

    op.drop_index(
        "ix_supplier_payments_supplier_id",
        table_name="supplier_payments",
    )

    op.drop_table("supplier_payments")