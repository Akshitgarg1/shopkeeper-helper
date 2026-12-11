"""add customer balance nonnegative constraint

Revision ID: d3d4d9a79696
Revises: c0e659ac4ad8
Create Date: 2026-12-11 13:56:21.687904

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'd3d4d9a79696'
down_revision: Union[str, Sequence[str], None] = 'c0e659ac4ad8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_check_constraint(
        "check_customer_balance_nonnegative",
        "customers",
        "current_balance >= 0"
    )


def downgrade() -> None:
    op.drop_constraint(
        "check_customer_balance_nonnegative",
        "customers",
        type_="check"
    )
