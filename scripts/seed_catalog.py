"""Seed the catalog with what the paper ticket actually charges (Plan 0001 §10).

A starting point, not a source of truth: it fills in what a new database does not
have and never touches what is already there. Names, piece ranges, prices and
garments are the administrator's from the first day (Plan 0010 D4), so running
this again — every deployment guide says "seed" somewhere — must not put the old
ones back.

Services are matched by their code, which nobody can change. Garments only have
their name, which anybody can: they are planted when there are none, because
"there is no «Medias»" also describes the day someone renamed it "Calcetas".

    python -m scripts.seed_catalog
"""

import asyncio
from datetime import date
from decimal import Decimal
from uuid import UUID

from sqlalchemy import func, select

from src.core.database import AsyncSessionFactory
from src.modules.catalog.models import (
    GarmentType,
    PricingMode,
    ServiceOption,
    ServicePrice,
    ServiceType,
)

#: The date the seeded prices start from. Kept in the past so an order captured
#: today always finds a price in force.
PRICES_VALID_FROM = date(2026, 1, 1)

#: (code, name, price, min_quantity, max_quantity) of one option of a tiered service.
SeedOption = tuple[str, str, str, int | None, int | None]
#: (code, name, pricing_mode, unit_label, price, options) of one service.
SeedService = tuple[str, str, PricingMode, str | None, str | None, tuple[SeedOption, ...]]

SERVICES: tuple[SeedService, ...] = (
    (
        "wash_by_weight",
        "Lavado por peso",
        PricingMode.PER_UNIT,
        "lb",
        "2.50",
        (),
    ),
    (
        "wash_tub",
        # "Lavado" a secas, como lo pide el mostrador: es el servicio de todos
        # los días y el tamaño de la tina ya lo dice la opción. La unidad sigue
        # siendo la tina, así que la línea se lee "Q30.00 por tina".
        "Lavado",
        PricingMode.TIERED,
        "tina",
        None,
        (
            # El nombre del tamaño solo: la opción se lee bajo el servicio, y
            # repetir "tina" en cada fila llena la boleta de ruido.
            ("G", "Grande", "30.00", None, None),
            ("E", "Mediano", "25.00", None, None),
            ("P", "Pequeño", "20.00", None, None),
        ),
    ),
    (
        "dry",
        "Secado",
        PricingMode.TIERED,
        "ciclo",
        None,
        (
            ("T40", "Secado 40 min", "20.00", None, None),
            ("T50", "Secado 50 min", "25.00", None, None),
            ("T60", "Secado 60 min", "30.00", None, None),
        ),
    ),
    (
        "hand_wash",
        "Lavado a mano",
        PricingMode.TIERED,
        "nivel",
        None,
        (
            ("N2", "Nivel 2 (1 a 4 piezas)", "5.00", 1, 4),
            ("N3", "Nivel 3 (5 a 9 piezas)", "10.00", 5, 9),
            ("N4", "Nivel 4 (10 a 13 piezas)", "15.00", 10, 13),
        ),
    ),
    ("extra_softener", "Rins (suavizante)", PricingMode.PER_UNIT, "aplicación", "10.00", ()),
    ("extra_spin", "Spin (centrifugado)", PricingMode.PER_UNIT, "ciclo", "5.00", ()),
    ("extra_dry_time", "Tiempo extra de secado", PricingMode.PER_UNIT, "lapso 10 min", "5.00", ()),
    ("urgent_service", "Servicio urgente", PricingMode.PER_UNIT, "pedido", "10.00", ()),
    # Variable: the courier sets the amount, so there is no catalog price.
    ("pickup", "Recepción a domicilio", PricingMode.VARIABLE, None, None, ()),
    ("delivery", "Entrega a domicilio", PricingMode.VARIABLE, None, None, ()),
)

#: The 21 garment kinds printed on the ticket, in the order they appear on it.
GARMENT_TYPES: tuple[str, ...] = (
    "Blusa",
    "Camisa",
    "Camiseta",
    "Chamarra/Poncho/Edredón",
    "Cobertor",
    "Chumpa",
    "Falda",
    "Licra",
    "Mixtos",
    "Medias",
    "Pantalón",
    "Pants/Pijama",
    "Playera/Polo",
    "Ropa de Niño",
    "Sábana",
    "Sobrefunda",
    "Short",
    "Suéter",
    "Toalla grande",
    "Toalla de manos",
    "Vestido",
)


async def seed_catalog() -> None:
    async with AsyncSessionFactory() as session:
        created_services = 0
        for order, (code, name, mode, unit, price, options) in enumerate(SERVICES):
            if await session.scalar(select(ServiceType.id).where(ServiceType.code == code)):
                continue
            service = ServiceType(
                code=code, name=name, pricing_mode=mode, unit_label=unit, sort_order=order
            )
            session.add(service)
            await session.flush()
            created_services += 1
            if price is not None:
                session.add(_price(service.id, None, price))
            for option_order, (option_code, option_name, amount, low, high) in enumerate(options):
                option = ServiceOption(
                    service_type_id=service.id,
                    code=option_code,
                    name=option_name,
                    min_quantity=low,
                    max_quantity=high,
                    sort_order=option_order,
                )
                session.add(option)
                await session.flush()
                session.add(_price(service.id, option.id, amount))

        created_garments = 0
        if not await session.scalar(select(func.count()).select_from(GarmentType)):
            session.add_all(
                GarmentType(name=name, sort_order=order) for order, name in enumerate(GARMENT_TYPES)
            )
            created_garments = len(GARMENT_TYPES)

        await session.commit()
        print(
            f"Catalog seeded: {created_services} services and {created_garments} garment types "
            "created, everything else left as it was."
        )


def _price(service_type_id: UUID, service_option_id: UUID | None, amount: str) -> ServicePrice:
    return ServicePrice(
        service_type_id=service_type_id,
        service_option_id=service_option_id,
        price=Decimal(amount),
        valid_from=PRICES_VALID_FROM,
    )


if __name__ == "__main__":
    asyncio.run(seed_catalog())
