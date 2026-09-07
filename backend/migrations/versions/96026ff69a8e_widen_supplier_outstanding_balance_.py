"""widen supplier outstanding balance precision

Revision ID: 96026ff69a8e
Revises: adcfb322c89c
Create Date: 2026-07-28 15:46:18.690005

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '96026ff69a8e'
down_revision: Union[str, Sequence[str], None] = 'adcfb322c89c'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "suppliers",
        "outstanding_balance",
        existing_type=sa.Numeric(precision=10, scale=2),
        type_=sa.Numeric(precision=14, scale=2),
        existing_nullable=True,
    )


def downgrade() -> None:
    op.alter_column(
        "suppliers",
        "outstanding_balance",
        existing_type=sa.Numeric(precision=14, scale=2),
        type_=sa.Numeric(precision=10, scale=2),
        existing_nullable=True,
    )