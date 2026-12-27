# Market tape QA

Two trades hit the same millisecond. One arrives twice. How many shares traded?

At the ACME open, the answer is **150**. Count every message and you get 250. Keep the first trade per timestamp and you get 100. Both bugs produce a plausible chart.

This repo turns a synthetic JSONL feed into daily OHLCV bars with dollar turnover and VWAP. All symbols, trades and amendments are invented. The engine uses the Python standard library. Only the tests need pytest.

## Run it

From the repo root, use Python 3.11+ on a system with IANA time zone data.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
pytest -v
PYTHONPATH=src python -m tape_qa data/regular_session.jsonl
```

Expected output

```csv
day,symbol,open,high,low,close,volume,turnover,vwap
2024-01-08,ACME,10.10,10.30,10.05,10.30,400,4070.00,10.175
```

Run both tapes together with `PYTHONPATH=src python -m tape_qa data/*.jsonl`. The result has four bars, one per symbol and New York session date.

## Check the arithmetic

In [regular_session.jsonl](data/regular_session.jsonl), two messages arrive after the close. One fixes the day's high and the other removes its low. Filtering messages by arrival time would leave both bad trades on the chart.

| Trade | What happened | Shares counted | Turnover |
| --- | --- | ---: | ---: |
| a1 | 100 at $10.10, replayed once | 100 | $1,010.00 |
| a2 | 50 at $10.20 in the same millisecond | 50 | $510.00 |
| a3 | 1,000 at $99.99 corrected to 100 at $10.05 | 100 | $1,005.00 |
| a4 | 999 at $0.01 cancelled | 0 | $0.00 |
| a5 | 150 at $10.30 one millisecond before the close | 150 | $1,545.00 |
| **Total** | | **400** | **$4,070.00** |

VWAP is $4,070.00 / 400 = **$10.175**. Binary floats cannot represent many decimal prices exactly. Rounding each print to cents also loses subcent trades. Prices enter as strings, turnover stays exact in `Decimal`, and only the final division rounds at 28 significant digits, half even.

## Replay rules

- Read files and lines in delivery order. Every message has a unique `event_id`. An identical replay does nothing. Reusing an ID with different trade data fails the run.
- A `correct` or `cancel` names the original trade ID in `ref`. The latest correction replaces price and size at the original execution time. Cancellation is final. A new amendment to an unknown or cancelled trade fails.
- Sort surviving prints by execution time. Ties keep their original delivery order, so open and close are deterministic.

## The Phoenix trap

Phoenix stays on UTC-7. New York changes clocks. A fixed 7:30 AM Phoenix filter drops the first hour of summer trading. The tests check the Friday and Monday on either side of both clock changes.

| Session | New York | UTC | Phoenix |
| --- | --- | --- | --- |
| Winter (EST) | 09:30 to 16:00 | 14:30 to 21:00 | 07:30 to 14:00 |
| Summer (EDT) | 09:30 to 16:00 | 13:30 to 20:00 | 06:30 to 13:00 |
| July 3 fixture | 09:30 to 13:00 | 13:30 to 17:00 | 06:30 to 10:00 |

The open counts. The close does not. [The boundary tape](data/dst_and_early_close.jsonl) puts trades one millisecond apart across the cutoff. The calendar covers weekdays and a single early close on 2024-07-03. It has no holiday schedule.

[Riley Lenahan](https://rillenahan1234.github.io/lenahan-systems/) · [GitHub](https://github.com/rillenahan1234)
