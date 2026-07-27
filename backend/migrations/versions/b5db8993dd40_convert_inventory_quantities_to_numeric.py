"""convert inventory quantities to numeric

Revision ID: b5db8993dd40
Revises:
Create Date: 2026-07-21 15:25:17.177916

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b5db8993dd40"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "inventory",
        "current_stock",
        existing_type=sa.Integer(),
        type_=sa.Numeric(
            precision=14,
            scale=4,
        ),
        existing_nullable=True,
        nullable=False,
        server_default="0",
        postgresql_using=(
            "current_stock::numeric(14,4)"
        ),
    )

    op.alter_column(
        "inventory_movements",
        "change_quantity",
        existing_type=sa.Integer(),
        type_=sa.Numeric(
            precision=14,
            scale=4,
        ),
        existing_nullable=False,
        postgresql_using=(
            "change_quantity::numeric(14,4)"
        ),
    )

    op.alter_column(
        "production_batch_materials",
        "quantity_used",
        existing_type=sa.Integer(),
        type_=sa.Numeric(
            precision=14,
            scale=4,
        ),
        existing_nullable=False,
        postgresql_using=(
            "quantity_used::numeric(14,4)"
        ),
    )


def downgrade() -> None:
    op.alter_column(
        "production_batch_materials",
        "quantity_used",
        existing_type=sa.Numeric(
            precision=14,
            scale=4,
        ),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using=(
            "ROUND(quantity_used)::integer"
        ),
    )

    op.alter_column(
        "inventory_movements",
        "change_quantity",
        existing_type=sa.Numeric(
            precision=14,
            scale=4,
        ),
        type_=sa.Integer(),
        existing_nullable=False,
        postgresql_using=(
            "ROUND(change_quantity)::integer"
        ),
    )

    op.alter_column(
        "inventory",
        "current_stock",
        existing_type=sa.Numeric(
            precision=14,
            scale=4,
        ),
        type_=sa.Integer(),
        existing_nullable=False,
        server_default=None,
        postgresql_using=(
            "ROUND(current_stock)::integer"
        ),
    )