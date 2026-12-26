"""The date lock of D9, as a contract the other modules can hold.

Closing a day freezes it: tickets, payments, expenses and supply sales of that
date stop moving. The check has to live in the services and not at the endpoints,
because an operation arriving from a device (Plan 0004 §6.4) must be refused by
the same rule as an HTTP request — and it reaches the service directly.

Which leaves a direction problem: `daily_close` reads `orders`, `inventory` and
`expenses` to add the day up, so those three cannot import it back. They import
*this* module instead, which knows nothing about the rest of the close — the same
inversion PR 8 used to book a lot's expense.

**What the lock is on:** the date of the event being written, not the age of the
paper it is written on. Clothes taken on Monday are still handed back on
Wednesday after Monday is closed — the delivery is Wednesday's event. What is
refused is anything that would change what a closed day already recorded.
"""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from typing import Protocol

from src.core.business_time import business_date
from src.core.exceptions import ConflictError

#: How far back a device may say something happened. Past this its clock is wrong,
#: and money must not land on a day nobody will ever look at again.
MAX_BACKDATE = timedelta(days=30)


class ClosedDays(Protocol):
    """Answers the only question the other services need to ask."""

    async def is_closed(self, day: date) -> bool: ...


async def ensure_open(days: ClosedDays | None, day: date) -> None:
    """Refuse to touch a day that has already been accounted for.

    `None` means no lock is wired — the case in unit tests, where there is no
    close to consult. Every path that serves a request passes one.
    """
    if days is None:
        return
    if await days.is_closed(day):
        raise ConflictError(
            f"Day {day} is already closed; ask an administrator to reopen it."
        )


async def moment_on_the_books(days: ClosedDays | None, occurred_at: datetime | None) -> datetime:
    """When something happened at the counter, as far as the books go.

    Over HTTP that is now. An operation replayed from a device happened when
    somebody tapped the button, which may be hours before there was signal: Q50
    taken on Monday night belong to Monday's drawer, not to the Tuesday morning
    the phone found the network.

    The device's word is taken only while it can be: a moment in the future, one
    too old, or one that falls on a day already closed is written down as now.
    The money did come in, and refusing it over its timestamp would leave it out
    of every day instead of on the wrong one.
    """
    now = datetime.now(UTC)
    if occurred_at is None:
        return now
    moment = occurred_at if occurred_at.tzinfo is not None else occurred_at.replace(tzinfo=UTC)
    if moment > now or now - moment > MAX_BACKDATE:
        return now
    if days is not None and await days.is_closed(business_date(moment)):
        return now
    return moment
