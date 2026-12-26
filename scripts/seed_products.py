"""Seed the three supplies the sheet names (Plan 0005 §8.3).

Idempotent: they are planted when there are no products at all. The business
renames and corrects them from the app, and looking for "Detergente" by name
after somebody called it "Detergente en polvo" would plant a second one.

Only the products. **No lots** — a lot is a purchase that happened, with a
quantity, a cost and a correlative that someone will read off a bottle. Inventing
one would put stock on the shelf that is not there, and the first sale would take
it out of a batch that never arrived. The real ones go in from the app, or from
the expense that pays for them (§6.3).

Images are not seeded either: the admin uploads them afterwards (D10).

    python -m scripts.seed_products
"""

import asyncio

from sqlalchemy import func, select

from src.core.database import AsyncSessionFactory
from src.modules.inventory.models import Product

#: (name, unit, description, sort_order)
PRODUCTS: tuple[tuple[str, str, str, int], ...] = (
    ("Detergente", "bolsa", "Detergente en polvo para lavado.", 1),
    ("Suavizante", "bote", "Suavizante de telas.", 2),
    ("Cloro", "galón", "Cloro para blanqueado y limpieza.", 3),
)


async def seed_products() -> None:
    async with AsyncSessionFactory() as session:
        created = 0
        if not await session.scalar(select(func.count()).select_from(Product)):
            session.add_all(
                Product(name=name, unit=unit, description=description, sort_order=sort_order)
                for name, unit, description, sort_order in PRODUCTS
            )
            created = len(PRODUCTS)

        await session.commit()
        print(f"Products seeded: {created} of {len(PRODUCTS)} created.")


if __name__ == "__main__":
    asyncio.run(seed_products())
