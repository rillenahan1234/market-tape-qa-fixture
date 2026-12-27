"""Read events in delivery order and resolve amendments by original trade ID."""

import json
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path


@dataclass(frozen=True)
class Trade:
    event_id: str
    ts: datetime
    symbol: str
    price: Decimal
    size: int


@dataclass(frozen=True)
class Correction:
    event_id: str
    ts: datetime
    ref: str
    price: Decimal
    size: int


@dataclass(frozen=True)
class Cancel:
    event_id: str
    ts: datetime
    ref: str


Event = Trade | Correction | Cancel


def _text(row: dict, key: str) -> str:
    value = row[key]
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"expected a nonempty string for {key}")
    return value


def parse_event(line: str) -> Event:
    row = json.loads(line)
    event_id = _text(row, "event_id")
    ts = datetime.fromisoformat(_text(row, "ts"))
    if ts.tzinfo is None:
        raise ValueError("timestamp needs a UTC offset")
    ts = ts.astimezone(UTC)

    kind = row["kind"]
    if kind == "cancel":
        return Cancel(event_id, ts, _text(row, "ref"))
    if kind not in ("trade", "correct"):
        raise ValueError(f"unknown event kind {kind!r}")

    price = Decimal(_text(row, "price"))
    size = row["size"]
    if not price.is_finite() or price <= 0:
        raise ValueError("price must be finite and positive")
    if type(size) is not int or size <= 0:
        raise ValueError("size must be a positive integer")
    if kind == "correct":
        return Correction(event_id, ts, _text(row, "ref"), price, size)
    return Trade(event_id, ts, _text(row, "symbol"), price, size)


def read_tape(path: Path) -> Iterator[Event]:
    with path.open(encoding="utf-8") as lines:
        for number, line in enumerate(lines, 1):
            try:
                yield parse_event(line)
            except KeyError as exc:
                raise ValueError(f"{path}:{number}: missing field {exc}") from exc
            except (ValueError, TypeError, InvalidOperation) as exc:
                raise ValueError(f"{path}:{number}: {exc}") from exc


def reconcile(events: Iterable[Event]) -> list[Trade]:
    seen: dict[str, Event] = {}
    active: dict[str, Trade] = {}
    for event in events:
        if event.event_id in seen:
            if event != seen[event.event_id]:
                raise ValueError(f"conflicting replay of {event.event_id}")
            continue
        seen[event.event_id] = event

        if isinstance(event, Trade):
            active[event.event_id] = event
        elif event.ref not in active:
            raise ValueError(f"{event.event_id}: no active trade {event.ref}")
        elif isinstance(event, Cancel):
            del active[event.ref]
        else:
            # Keep the original execution time and tie position in the tape.
            active[event.ref] = replace(
                active[event.ref], price=event.price, size=event.size
            )

    return sorted(active.values(), key=lambda trade: trade.ts)
