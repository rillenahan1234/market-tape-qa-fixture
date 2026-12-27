from datetime import date, datetime
from decimal import Decimal, localcontext

from tape_qa.bars import Bar, daily_bars
from tape_qa.tape import Trade, read_tape


def test_regular_session_reconciles_to_hand_checked_bar(regular):
    assert daily_bars(regular) == [
        Bar(
            date(2024, 1, 8),
            "ACME",
            Decimal("10.10"),
            Decimal("10.30"),
            Decimal("10.05"),
            Decimal("10.30"),
            400,
            Decimal("4070.00"),
            Decimal("10.175"),
        )
    ]


def test_bars_are_separate_by_symbol_and_session(regular, data_dir):
    other = list(read_tape(data_dir / "dst_and_early_close.jsonl"))
    bars = daily_bars(other + regular)
    assert [(str(b.day), b.symbol, b.volume, b.turnover, b.vwap) for b in bars] == [
        ("2024-01-08", "ACME", 400, Decimal("4070.00"), Decimal("10.175")),
        ("2024-01-08", "TEST", 20, Decimal("405.00"), Decimal("20.25")),
        ("2024-07-03", "TEST", 25, Decimal("753.75"), Decimal("30.15")),
        ("2024-07-08", "TEST", 30, Decimal("1207.50"), Decimal("40.25")),
    ]


def test_repeating_vwap_rounds_once_independent_of_caller_precision():
    ts = datetime.fromisoformat("2024-01-08T14:30:00Z")
    with localcontext() as ctx:
        ctx.prec = 3
        (bar,) = daily_bars(
            [
                Trade("a", ts, "TEST", Decimal("0.1001"), 1),
                Trade("b", ts, "TEST", Decimal("0.2001"), 2),
            ]
        )
    assert bar.turnover == Decimal("0.5003")
    assert bar.vwap == Decimal("0.1667666666666666666666666667")


def test_subcent_print_survives_large_turnover():
    ts = datetime.fromisoformat("2024-01-08T14:30:00Z")
    (bar,) = daily_bars(
        [
            Trade("a", ts, "TEST", Decimal(1000000000000), 10**12),
            Trade("b", ts, "TEST", Decimal("0.0001"), 1),
        ]
    )
    assert bar.turnover == Decimal("1000000000000000000000000.0001")
