"""refactor retailer master for finance

Revision ID: 81d27b8c0c70
Revises: 7272100ca5d9
Create Date: 2026-07-27 23:37:37.910434

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '81d27b8c0c70'
down_revision: Union[str, Sequence[str], None] = '7272100ca5d9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""

    # Protect the NOT NULL migration from existing null balances.
    op.execute(
        """
        UPDATE retailers
        SET outstanding_balance = 0
        WHERE outstanding_balance IS NULL
        """
    )

    op.alter_column(
        "retailers",
        "outstanding_balance",
        existing_type=sa.Numeric(
            precision=10,
            scale=2,
        ),
        type_=sa.Numeric(
            precision=14,
            scale=2,
        ),
        existing_nullable=True,
        nullable=False,
        server_default=sa.text("0"),
    )

    # Protect the NOT NULL migration from any legacy null timestamps.
    op.execute(
        """
        UPDATE retailers
        SET created_at = NOW()
        WHERE created_at IS NULL
        """
    )

    op.alter_column(
        "retailers",
        "created_at",
        existing_type=postgresql.TIMESTAMP(
            timezone=True,
        ),
        existing_nullable=True,
        nullable=False,
        existing_server_default=sa.text("now()"),
    )


def downgrade() -> None:
    """Downgrade schema."""

    op.alter_column(
        "retailers",
        "created_at",
        existing_type=postgresql.TIMESTAMP(
            timezone=True,
        ),
        existing_nullable=False,
        nullable=True,
        existing_server_default=sa.text("now()"),
    )

    op.alter_column(
        "retailers",
        "outstanding_balance",
        existing_type=sa.Numeric(
            precision=14,
            scale=2,
        ),
        type_=sa.Numeric(
            precision=10,
            scale=2,
        ),
        existing_nullable=False,
        nullable=True,
        server_default=None,
    )