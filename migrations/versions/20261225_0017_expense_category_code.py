"""the expense category purchases are booked under, by code

Buying supplies looked its category up by name, and the name is something the
administrator changes from the app: renamed, the purchase was refused with
nothing on screen to explain it. The code is what the system knows it by.

Revision ID: 20261225_0017
Revises: 20261224_0016
Create Date: 2026-12-25 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261225_0017"
down_revision: str | Sequence[str] | None = "20261224_0016"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("expense_categories", sa.Column("code", sa.String(length=40), nullable=True))
    op.create_unique_constraint("uq_expense_categories_code", "expense_categories", ["code"])
    op.execute(
        "UPDATE expense_categories SET code = 'supply_purchase' "
        "WHERE lower(name) = 'compra de insumos'"
    )


def downgrade() -> None:
    op.drop_constraint("uq_expense_categories_code", "expense_categories", type_="unique")
    op.drop_column("expense_categories", "code")
