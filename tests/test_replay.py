from dataclasses import replace
from datetime import datetime
from decimal import Decimal

import pytest

from tape_qa.bars import daily_bars
from tape_qa.tape import Cancel, Correction, Trade, reconcile

OPEN = datetime.fromisoformat("2024-01-08T14:30:00Z")
LATE = datetime.fromisoformat("2024-01-08T21:02:00Z")
FIRST = Trade("one", OPEN, "ACME", Decimal("10.10"), 100)
SECOND = Trade("two", OPEN, "ACME", Decimal("10.20"), 50)
FIX = Correction("fix", LATE, "one", Decimal("10.15"), 30)
VOID = Cancel("void", LATE, "one")


def test_replaying_entire_tape_preserves_totals(regular):
    assert daily_bars(regular * 2) == daily_bars(regular)


def test_duplicate_trade_counts_once():
    (bar,) = daily_bars([FIRST, FIRST])
    assert (bar.volume, bar.turnover) == (100, Decimal("1010.00"))


def test_same_millisecond_preserves_both_prints_and_delivery_order():
    (bar,) = daily_bars([SECOND, FIRST])
    assert (bar.open, bar.close) == (SECOND.price, FIRST.price)
    assert (bar.volume, bar.turnover) == (150, Decimal("1520.00"))


def test_conflicting_replay_fails_loudly():
    with pytest.raises(ValueError, match="conflicting replay of one"):
        reconcile([FIRST, replace(FIRST, size=200)])


def test_late_correction_keeps_opening_position():
    (bar,) = daily_bars([FIRST, SECOND, FIX])
    assert (bar.open, bar.close) == (FIX.price, SECOND.price)
    assert (bar.volume, bar.turnover) == (80, Decimal("814.50"))


def test_older_replayed_correction_cannot_overwrite_latest():
    latest = replace(FIX, event_id="fix2", price=Decimal("10.17"), size=60)
    assert reconcile([FIRST, FIX, latest, FIX]) == [
        replace(FIRST, price=Decimal("10.17"), size=60)
    ]


def test_cancel_removes_corrected_trade_even_after_replay():
    assert daily_bars([FIRST, FIX, VOID, FIRST, FIX, VOID]) == []


def test_correction_cannot_revive_cancelled_trade():
    with pytest.raises(ValueError, match="fix: no active trade one"):
        reconcile([FIRST, VOID, FIX])


def test_unknown_cancel_is_rejected():
    with pytest.raises(ValueError, match="void: no active trade one"):
        reconcile([VOID])


def test_execution_time_wins_over_delivery_order():
    later = replace(SECOND, ts=datetime.fromisoformat("2024-01-08T15:00:00Z"))
    (bar,) = daily_bars([later, FIRST])
    assert (bar.open, bar.close) == (FIRST.price, SECOND.price)
