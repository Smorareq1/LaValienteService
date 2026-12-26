"""the day a late expense was paid

An expense has one date, and it means the day it was owed. Something left
pending and settled later therefore had nowhere to say when: marking it as paid
took the cash out of a drawer that had been counted days before, and once that
day was closed it could not be marked at all.

`paid_on` is that date, and only exists when it differs: empty means the money
left on `expense_date`, which is what every row written until now already says.
No backfill, then, and nothing for the devices to download again.

Revision ID: 20261224_0016
Revises: 20260809_0015
Create Date: 2026-12-24 00:00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261224_0016"
down_revision: str | Sequence[str] | None = "20260809_0015"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("expenses", sa.Column("paid_on", sa.Date(), nullable=True))
    op.create_index("ix_expenses_paid_on", "expenses", ["paid_on"])


def downgrade() -> None:
    op.drop_index("ix_expenses_paid_on", table_name="expenses")
    op.drop_column("expenses", "paid_on")
