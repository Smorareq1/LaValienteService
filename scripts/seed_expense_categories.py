"""Seed the expense categories the sheet shows (Plan 0005 §8.3).

Idempotent: they are planted when there are none. The list is still open (§10
question 3 — "Secadora Q20": maintenance, tokens, rent?), so the business renames
and adds from the app and a re-run must not undo that.

One of them is load-bearing and not just convenient: `Compra de insumos` is where
a lot purchase is booked (§6.3). The code finds it by `code`, which does not
change when somebody renames it, so that one is made sure of on every run.

    python -m scripts.seed_expense_categories
"""

import asyncio

from sqlalchemy import func, select

from src.core.database import AsyncSessionFactory
from src.modules.expenses.models import (
    OVERTIME_CATEGORY,
    SUPPLY_PURCHASE_CATEGORY,
    SUPPLY_PURCHASE_CODE,
    ExpenseCategory,
)

#: (name, sort_order)
CATEGORIES: tuple[tuple[str, int], ...] = (
    (OVERTIME_CATEGORY, 1),
    ("Gas", 2),
    ("Transporte (moto)", 3),
    (SUPPLY_PURCHASE_CATEGORY, 4),
    ("Mantenimiento de equipo", 5),
    ("Otros", 6),
)


async def seed_expense_categories() -> None:
    async with AsyncSessionFactory() as session:
        empty = not await session.scalar(select(func.count()).select_from(ExpenseCategory))
        purchases = await session.scalar(
            select(ExpenseCategory.id).where(ExpenseCategory.code == SUPPLY_PURCHASE_CODE)
        )
        created = 0
        for name, sort_order in CATEGORIES:
            is_purchases = name == SUPPLY_PURCHASE_CATEGORY
            if not (empty or (is_purchases and purchases is None)):
                continue
            session.add(
                ExpenseCategory(
                    name=name,
                    code=SUPPLY_PURCHASE_CODE if is_purchases else None,
                    sort_order=sort_order,
                )
            )
            created += 1

        await session.commit()
        print(f"Expense categories seeded: {created} of {len(CATEGORIES)} created.")


if __name__ == "__main__":
    asyncio.run(seed_expense_categories())
