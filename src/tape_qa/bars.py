"""One bar per symbol and New York trading date."""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time
from decimal import ROUND_HALF_EVEN, Context, Decimal, Inexact, localcontext
from zoneinfo import ZoneInfo

from .tape import Event, Trade, reconcile

NEW_YORK = ZoneInfo("America/New_York")
EARLY_CLOSES = {date(2024, 7, 3): time(13)}


def session_date(ts: datetime) -> date | None:
    if ts.tzinfo is None:
        raise ValueError("timestamp needs a UTC offset")
    local = ts.astimezone(NEW_YORK)
    close = EARLY_CLOSES.get(local.date(), time(16))
    if local.weekday() < 5 and time(9, 30) <= local.time() < close:
        return local.date()
    return None


@dataclass(frozen=True)
class Bar:
    day: date
    symbol: str
    open: Decimal
    high: Decimal
    low: Decimal
    close: Decimal
    volume: int
    turnover: Decimal
    vwap: Decimal


def _aggregate(day: date, symbol: str, trades: list[Trade]) -> Bar:
    prices = [trade.price for trade in trades]
    volume = sum(trade.size for trade in trades)
    # Allow enough digits for the full price range, share count and fractional cents.
    places = (
        max(p.adjusted() for p in prices)
        - min(p.as_tuple().exponent for p in prices)
        + 1
    )
    with localcontext(Context(prec=places + len(str(volume)))) as ctx:
        ctx.traps[Inexact] = True
        turnover = sum((trade.price * trade.size for trade in trades), Decimal(0))
    with localcontext(Context(prec=28, rounding=ROUND_HALF_EVEN)):
        vwap = turnover / volume
    return Bar(
        day,
        symbol,
        prices[0],
        max(prices),
        min(prices),
        prices[-1],
        volume,
        turnover,
        vwap,
    )


def daily_bars(events: Iterable[Event]) -> list[Bar]:
    groups: dict[tuple[date, str], list[Trade]] = defaultdict(list)
    for trade in reconcile(events):
        day = session_date(trade.ts)
        if day is not None:
            groups[day, trade.symbol].append(trade)
    return [
        _aggregate(day, symbol, trades)
        for (day, symbol), trades in sorted(groups.items())
    ]
