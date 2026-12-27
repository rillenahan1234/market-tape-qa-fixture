from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from tape_qa.bars import session_date


@pytest.mark.parametrize(
    "stamp, included",
    [
        ("2024-01-08T14:29:59.999Z", False),
        ("2024-01-08T14:30:00.000Z", True),
        ("2024-01-08T20:59:59.999Z", True),
        ("2024-01-08T21:00:00.000Z", False),
        ("2024-07-08T13:29:59.999Z", False),
        ("2024-07-08T13:30:00.000Z", True),
        ("2024-07-08T19:59:59.999Z", True),
        ("2024-07-08T20:00:00.000Z", False),
        ("2024-07-03T16:59:59.999Z", True),
        ("2024-07-03T17:00:00.000Z", False),
        ("2024-07-06T15:00:00.000Z", False),
    ],
)
def test_new_york_window(stamp, included):
    expected = date.fromisoformat(stamp[:10]) if included else None
    assert session_date(datetime.fromisoformat(stamp)) == expected


@pytest.mark.parametrize(
    "day, phoenix_hour",
    [
        ("2024-03-08", 7),  # Friday before spring forward
        ("2024-03-11", 6),
        ("2024-11-01", 6),  # Friday before fall back
        ("2024-11-04", 7),
    ],
)
def test_phoenix_clock_at_new_york_open(day, phoenix_hour):
    opening = datetime.fromisoformat(day).replace(
        hour=phoenix_hour, minute=30, tzinfo=ZoneInfo("America/Phoenix")
    )
    assert opening.utcoffset() == timedelta(hours=-7)
    assert session_date(opening - timedelta(milliseconds=1)) is None
    assert session_date(opening) == date.fromisoformat(day)
