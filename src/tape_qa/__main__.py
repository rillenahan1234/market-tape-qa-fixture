"""Print reconciled daily bars as CSV."""

import argparse
import csv
import sys
from dataclasses import astuple, fields
from pathlib import Path

from .bars import Bar, daily_bars
from .tape import read_tape


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m tape_qa", description=__doc__)
    parser.add_argument(
        "paths", type=Path, nargs="+", help="JSONL files in delivery order"
    )
    args = parser.parse_args()
    try:
        bars = daily_bars(event for path in args.paths for event in read_tape(path))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(field.name for field in fields(Bar))
    writer.writerows(astuple(bar) for bar in bars)


if __name__ == "__main__":
    main()
