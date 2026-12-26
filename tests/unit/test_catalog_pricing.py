"""Price resolution — the rule the whole ticket total rests on (Plan 0001 D1/D2)."""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest
from pydantic import ValidationError

from src.core.exceptions import ConflictError, NotFoundError
from src.modules.catalog.models import PricingMode, ServiceOption, ServicePrice, ServiceType
from src.modules.catalog.schemas import (
    ServiceOptionLine,
    ServiceOptionsReplace,
    ServicePriceCreate,
)
from src.modules.catalog.service import CatalogService, resolve_price

SERVICE_ID = uuid4()
OPTION_ID = uuid4()


def price(
    amount: str,
    valid_from: date,
    valid_to: date | None = None,
    *,
    option_id=None,
) -> ServicePrice:
    return ServicePrice(
        service_type_id=SERVICE_ID,
        service_option_id=option_id,
        price=Decimal(amount),
        valid_from=valid_from,
        valid_to=valid_to,
    )


class TestResolvePrice:
    def test_picks_the_window_covering_the_date(self) -> None:
        prices = [
            price("2.50", date(2026, 1, 1), date(2026, 6, 30)),
            price("3.00", date(2026, 7, 1)),
        ]

        assert resolve_price(prices, (SERVICE_ID, None), date(2026, 3, 15)) == Decimal("2.50")
        assert resolve_price(prices, (SERVICE_ID, None), date(2026, 7, 22)) == Decimal("3.00")

    def test_boundaries_are_inclusive(self) -> None:
        prices = [price("2.50", date(2026, 1, 1), date(2026, 6, 30))]

        assert resolve_price(prices, (SERVICE_ID, None), date(2026, 1, 1)) == Decimal("2.50")
        assert resolve_price(prices, (SERVICE_ID, None), date(2026, 6, 30)) == Decimal("2.50")

    def test_returns_none_before_the_catalog_had_a_price(self) -> None:
        """An order dated before any price window must not silently cost zero."""
        prices = [price("2.50", date(2026, 1, 1))]

        assert resolve_price(prices, (SERVICE_ID, None), date(2025, 12, 31)) is None

    def test_option_prices_do_not_leak_into_the_service_price(self) -> None:
        prices = [price("30.00", date(2026, 1, 1), option_id=OPTION_ID)]

        assert resolve_price(prices, (SERVICE_ID, None), date(2026, 3, 1)) is None
        assert resolve_price(prices, (SERVICE_ID, OPTION_ID), date(2026, 3, 1)) == Decimal("30.00")

    def test_on_overlapping_windows_the_newest_start_wins(self) -> None:
        """Should not happen, but a bad import must not price at random."""
        prices = [
            price("2.50", date(2026, 1, 1)),
            price("3.00", date(2026, 5, 1)),
        ]

        assert resolve_price(prices, (SERVICE_ID, None), date(2026, 7, 1)) == Decimal("3.00")


class FakeCatalogRepository:
    """In-memory stand-in: these rules are pure logic, not persistence."""

    def __init__(self, service_type: ServiceType, open_price: ServicePrice | None = None) -> None:
        self.service_type = service_type
        self.open_price = open_price
        self.added: list[object] = []
        self.committed = False

    async def get_service_type(self, service_type_id):
        return self.service_type if service_type_id == self.service_type.id else None

    async def get_service_option(self, option_id):
        for option in self.service_type.options:
            if option.id == option_id:
                return option
        return None

    async def get_open_price(self, service_type_id, service_option_id):
        return self.open_price

    def add(self, instance: object) -> None:
        self.added.append(instance)

    async def commit(self) -> None:
        self.committed = True


def per_unit_service() -> ServiceType:
    service = ServiceType(
        code="wash_by_weight",
        name="Lavado por peso",
        pricing_mode=PricingMode.PER_UNIT,
    )
    service.id = SERVICE_ID
    service.options = []
    return service


def tiered_service() -> ServiceType:
    service = ServiceType(code="wash_tub", name="Lavado por tina", pricing_mode=PricingMode.TIERED)
    service.id = SERVICE_ID
    option = ServiceOption(code="G", name="Tina grande")
    option.id = OPTION_ID
    service.options = [option]
    return service


class TestRegisterPrice:
    async def test_opening_a_price_closes_the_previous_window(self) -> None:
        current = price("2.50", date(2026, 1, 1))
        repository = FakeCatalogRepository(per_unit_service(), open_price=current)
        service = CatalogService(repository)  # type: ignore[arg-type]

        created = await service.register_price(
            SERVICE_ID, ServicePriceCreate(price=Decimal("3.00"), valid_from=date(2026, 7, 1))
        )

        # The old window ends the day before the new one starts: no gap, no overlap.
        assert current.valid_to == date(2026, 6, 30)
        assert created.valid_from == date(2026, 7, 1)
        assert repository.committed is True

    async def test_first_price_needs_no_previous_window(self) -> None:
        repository = FakeCatalogRepository(per_unit_service(), open_price=None)
        service = CatalogService(repository)  # type: ignore[arg-type]

        created = await service.register_price(
            SERVICE_ID, ServicePriceCreate(price=Decimal("2.50"), valid_from=date(2026, 1, 1))
        )

        assert created.price == Decimal("2.50")

    async def test_a_price_cannot_start_before_the_one_in_force(self) -> None:
        """Backdating would leave two windows covering the same day."""
        repository = FakeCatalogRepository(
            per_unit_service(), open_price=price("2.50", date(2026, 7, 1))
        )
        service = CatalogService(repository)  # type: ignore[arg-type]

        with pytest.raises(ConflictError):
            await service.register_price(
                SERVICE_ID, ServicePriceCreate(price=Decimal("3.00"), valid_from=date(2026, 6, 1))
            )

    async def test_the_same_day_again_corrects_the_price(self) -> None:
        """Typed Q30 instead of Q3: it cannot wait until tomorrow to be fixed."""
        today = price("30.00", date(2026, 7, 1))
        repository = FakeCatalogRepository(per_unit_service(), open_price=today)
        service = CatalogService(repository)  # type: ignore[arg-type]

        corrected = await service.register_price(
            SERVICE_ID, ServicePriceCreate(price=Decimal("3.00"), valid_from=date(2026, 7, 1))
        )

        assert corrected is today
        assert today.price == Decimal("3.00")
        assert today.valid_to is None
        assert repository.added == []

    async def test_the_price_it_already_had_opens_nothing(self) -> None:
        current = price("2.50", date(2026, 1, 1))
        repository = FakeCatalogRepository(per_unit_service(), open_price=current)
        service = CatalogService(repository)  # type: ignore[arg-type]

        await service.register_price(
            SERVICE_ID, ServicePriceCreate(price=Decimal("2.50"), valid_from=date(2026, 7, 1))
        )

        assert current.valid_to is None
        assert repository.added == []

    async def test_tiered_service_requires_an_option(self) -> None:
        repository = FakeCatalogRepository(tiered_service())
        service = CatalogService(repository)  # type: ignore[arg-type]

        with pytest.raises(ConflictError):
            await service.register_price(
                SERVICE_ID, ServicePriceCreate(price=Decimal("30.00"), valid_from=date(2026, 1, 1))
            )

    async def test_per_unit_service_rejects_an_option(self) -> None:
        repository = FakeCatalogRepository(per_unit_service())
        service = CatalogService(repository)  # type: ignore[arg-type]

        with pytest.raises(ConflictError):
            await service.register_price(
                SERVICE_ID,
                ServicePriceCreate(
                    price=Decimal("2.50"), valid_from=date(2026, 1, 1), service_option_id=OPTION_ID
                ),
            )

    async def test_variable_service_has_no_catalog_price(self) -> None:
        """Pickup and delivery cost whatever the courier charges that day."""
        variable = ServiceType(
            code="delivery", name="Entrega a domicilio", pricing_mode=PricingMode.VARIABLE
        )
        variable.id = SERVICE_ID
        variable.options = []
        service = CatalogService(FakeCatalogRepository(variable))  # type: ignore[arg-type]

        with pytest.raises(ConflictError):
            await service.register_price(
                SERVICE_ID, ServicePriceCreate(price=Decimal("25.00"), valid_from=date(2026, 1, 1))
            )

    async def test_option_of_another_service_is_rejected(self) -> None:
        repository = FakeCatalogRepository(tiered_service())
        service = CatalogService(repository)  # type: ignore[arg-type]

        with pytest.raises(NotFoundError):
            await service.register_price(
                SERVICE_ID,
                ServicePriceCreate(
                    price=Decimal("30.00"), valid_from=date(2026, 1, 1), service_option_id=uuid4()
                ),
            )


class HandWash:
    """Two levels, as seeded, over a repository that keeps a price per option."""

    def __init__(self) -> None:
        self.service_type = ServiceType(
            code="hand_wash", name="Lavado a mano", pricing_mode=PricingMode.TIERED
        )
        self.service_type.id = SERVICE_ID
        self.few = self._option("N2", "Nivel 2", 1, 4, order=0)
        self.many = self._option("N3", "Nivel 3", 5, 9, order=1)
        self.service_type.options = [self.few, self.many]
        self.prices = [
            price("5.00", date(2026, 1, 1), option_id=self.few.id),
            price("10.00", date(2026, 1, 1), option_id=self.many.id),
        ]
        self.commits = 0

    @staticmethod
    def _option(code: str, name: str, low: int, high: int, *, order: int) -> ServiceOption:
        option = ServiceOption(
            code=code, name=name, min_quantity=low, max_quantity=high, sort_order=order
        )
        option.id = uuid4()
        option.is_active = True
        option.deleted_at = None
        return option

    async def get_service_type(self, _service_type_id):
        return self.service_type

    async def get_open_price(self, _service_type_id, service_option_id):
        return next(
            (
                row
                for row in self.prices
                if row.service_option_id == service_option_id and row.valid_to is None
            ),
            None,
        )

    def add(self, instance: ServicePrice) -> None:
        self.prices.append(instance)

    async def commit(self) -> None:
        self.commits += 1


def line(name: str, low: int | None, high: int | None, amount: str | None, *, id=None):
    return ServiceOptionLine(
        id=id,
        name=name,
        min_quantity=low,
        max_quantity=high,
        price=None if amount is None else Decimal(amount),
    )


class TestReplaceOptions:
    TODAY = date(2026, 12, 25)

    async def replace(self, catalog: HandWash, *lines: ServiceOptionLine) -> None:
        await CatalogService(catalog).replace_options(  # type: ignore[arg-type]
            SERVICE_ID, ServiceOptionsReplace(options=list(lines)), on_date=self.TODAY
        )

    async def test_the_ranges_move_together(self) -> None:
        """What was asked for: up to six pieces, and the next one starts at seven."""
        catalog = HandWash()

        await self.replace(
            catalog,
            line("Nivel 2", 1, 6, "5.00", id=catalog.few.id),
            line("Nivel 3", 7, 9, "10.00", id=catalog.many.id),
        )

        assert (catalog.few.min_quantity, catalog.few.max_quantity) == (1, 6)
        assert (catalog.many.min_quantity, catalog.many.max_quantity) == (7, 9)
        # Same prices: no new window, and nothing for the phones to download.
        assert len(catalog.prices) == 2
        assert catalog.commits == 1

    async def test_a_price_left_out_stays_as_it_was(self) -> None:
        catalog = HandWash()

        await self.replace(catalog, line("Pocas", 1, 4, None, id=catalog.few.id))

        assert catalog.few.name == "Pocas"
        assert [row.price for row in catalog.prices] == [Decimal("5.00"), Decimal("10.00")]

    async def test_a_new_price_starts_today(self) -> None:
        catalog = HandWash()

        await self.replace(
            catalog,
            line("Nivel 2", 1, 4, "6.00", id=catalog.few.id),
            line("Nivel 3", 5, 9, "10.00", id=catalog.many.id),
        )

        assert catalog.prices[0].valid_to == date(2026, 12, 24)
        assert catalog.prices[-1].price == Decimal("6.00")
        assert catalog.prices[-1].valid_from == self.TODAY

    async def test_a_new_option_gets_a_code_and_a_price_of_its_own(self) -> None:
        catalog = HandWash()

        await self.replace(
            catalog,
            line("Nivel 2", 1, 4, "5.00", id=catalog.few.id),
            line("Nivel 3", 5, 9, "10.00", id=catalog.many.id),
            line("Muchas", 10, None, "20.00"),
        )

        added = catalog.service_type.options[-1]
        assert added.code == "O1"
        assert added.sort_order == 2
        assert catalog.prices[-1].service_option_id == added.id

    async def test_what_is_left_out_is_retired_not_erased(self) -> None:
        """Last month's tickets still point at it."""
        catalog = HandWash()

        await self.replace(catalog, line("Todo", 1, None, "8.00", id=catalog.few.id))

        assert catalog.few.name == "Todo"
        assert catalog.many.is_active is False
        assert catalog.many in catalog.service_type.options

    async def test_an_option_of_another_service_is_refused(self) -> None:
        catalog = HandWash()

        with pytest.raises(NotFoundError):
            await self.replace(catalog, line("Ajena", 1, 4, "5.00", id=uuid4()))

        assert catalog.commits == 0

    async def test_only_a_tiered_service_has_options(self) -> None:
        repository = FakeCatalogRepository(per_unit_service())
        service = CatalogService(repository)  # type: ignore[arg-type]

        with pytest.raises(ConflictError, match="Only tiered"):
            await service.replace_options(
                SERVICE_ID,
                ServiceOptionsReplace(options=[line("Grande", None, None, "30.00")]),
                on_date=self.TODAY,
            )

    @pytest.mark.parametrize(
        "lines",
        [
            pytest.param([line("A", 1, 6, "5"), line("B", 5, 9, "10")], id="overlap"),
            pytest.param([line("A", 1, None, "5"), line("B", 5, 9, "10")], id="open ended first"),
            pytest.param([line("A", 6, 2, "5")], id="backwards"),
            pytest.param([line("A", 1, 4, None)], id="new without a price"),
            pytest.param([line("A", 1, 4, "5"), line("a", 5, 9, "10")], id="same name"),
        ],
    )
    def test_ranges_that_make_no_sense_never_reach_the_catalog(self, lines) -> None:
        with pytest.raises(ValidationError):
            ServiceOptionsReplace(options=lines)
