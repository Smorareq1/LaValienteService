from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.modules.catalog.models import PricingMode

CODE_PATTERN = r"^[a-z][a-z0-9_]*$"
OPTION_CODE_PATTERN = r"^[A-Za-z0-9]{1,20}$"


class ServiceOptionCreate(BaseModel):
    code: str = Field(pattern=OPTION_CODE_PATTERN)
    name: str = Field(min_length=1, max_length=120)
    min_quantity: int | None = Field(default=None, ge=0)
    max_quantity: int | None = Field(default=None, ge=0)
    sort_order: int = 0

    @model_validator(mode="after")
    def _check_range(self) -> ServiceOptionCreate:
        if (
            self.min_quantity is not None
            and self.max_quantity is not None
            and self.min_quantity > self.max_quantity
        ):
            raise ValueError("min_quantity cannot be greater than max_quantity.")
        return self


class ServiceOptionLine(BaseModel):
    """One option as the administrator left it, with what it costs today."""

    #: Omitted for an option that did not exist until now.
    id: UUID | None = None
    name: str = Field(min_length=1, max_length=120)
    min_quantity: int | None = Field(default=None, ge=0, le=9999)
    max_quantity: int | None = Field(default=None, ge=0, le=9999)
    #: What it costs from today. Omitted keeps the price it has, so moving a range
    #: does not depend on every option having one; a new option has to bring it.
    price: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2)

    @field_validator("name")
    @classmethod
    def _trim(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("The option needs a name.")
        return value.strip()


class ServiceOptionsReplace(BaseModel):
    """Everything a tiered service offers, in the order it is shown.

    The list whole and not one option at a time because they lean on each other:
    stretching "1 a 4 piezas" to six moves where the next one starts, and saved
    in two steps there would be a moment — or a dropped connection — in which
    five pieces cost two different things.
    """

    options: list[ServiceOptionLine] = Field(min_length=1, max_length=40)

    @model_validator(mode="after")
    def _check_options(self) -> ServiceOptionsReplace:
        if any(line.id is None and line.price is None for line in self.options):
            raise ValueError("A new option needs a price.")
        names = [line.name.casefold() for line in self.options]
        if len(set(names)) != len(names):
            raise ValueError("Two options cannot have the same name.")
        ids = [line.id for line in self.options if line.id is not None]
        if len(set(ids)) != len(ids):
            raise ValueError("The same option is listed twice.")

        ranged = sorted(
            (line.min_quantity or 0, line.max_quantity, line.name)
            for line in self.options
            if line.min_quantity is not None or line.max_quantity is not None
        )
        reached: int | None = -1
        for low, high, name in ranged:
            if high is not None and low > high:
                raise ValueError(f"'{name}' starts after it ends.")
            if reached is None or low <= reached:
                raise ValueError(f"'{name}' covers pieces another option already covers.")
            reached = high
        return self


class ServiceOptionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    min_quantity: int | None
    max_quantity: int | None
    is_active: bool
    sort_order: int
    version: int
    #: Price in force on the requested date; `None` when no price covers it.
    current_price: Decimal | None = None


class ServiceTypeCreate(BaseModel):
    code: str = Field(pattern=CODE_PATTERN, max_length=50)
    name: str = Field(min_length=1, max_length=120)
    pricing_mode: PricingMode
    unit_label: str | None = Field(default=None, max_length=30)
    sort_order: int = 0
    options: list[ServiceOptionCreate] = Field(default_factory=list)

    @model_validator(mode="after")
    def _check_options(self) -> ServiceTypeCreate:
        if self.pricing_mode is PricingMode.TIERED and not self.options:
            raise ValueError("A tiered service needs at least one option.")
        if self.pricing_mode is not PricingMode.TIERED and self.options:
            raise ValueError("Only tiered services can declare options.")
        return self


class ServiceTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    unit_label: str | None = Field(default=None, max_length=30)
    sort_order: int | None = None
    is_active: bool | None = None


class ServiceTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    name: str
    pricing_mode: PricingMode
    unit_label: str | None
    is_active: bool
    sort_order: int
    version: int
    #: Only for `per_unit` services; tiered services price per option.
    current_price: Decimal | None = None
    options: list[ServiceOptionRead] = Field(default_factory=list)


class ServicePriceCreate(BaseModel):
    """A new price window. The service closes the previous one (Plan 0001 §5.2)."""

    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    valid_from: date
    #: Required for tiered services, forbidden otherwise.
    service_option_id: UUID | None = None


class ServicePriceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_type_id: UUID
    service_option_id: UUID | None
    price: Decimal
    valid_from: date
    valid_to: date | None


class GarmentTypeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)
    sort_order: int = 0


class GarmentTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)
    sort_order: int | None = None
    is_active: bool | None = None


class GarmentTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    notes: str | None
    is_active: bool
    sort_order: int
    version: int
