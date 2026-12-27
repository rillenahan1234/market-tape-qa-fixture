import json

import pytest

from tape_qa.tape import read_tape


@pytest.mark.parametrize(
    "change, message",
    [
        ({"price": 0.1}, "string for price"),
        ({"price": "NaN"}, "finite and positive"),
        ({"size": 0}, "positive integer"),
        ({"size": True}, "positive integer"),
        ({"ts": "2024-01-08T09:30:00"}, "UTC offset"),
        ({"kind": "replace"}, "unknown event kind"),
    ],
)
def test_bad_record_identifies_file_and_line(tmp_path, change, message):
    row = {
        "event_id": "a",
        "kind": "trade",
        "ts": "2024-01-08T14:30:00Z",
        "symbol": "ACME",
        "price": "10.00",
        "size": 1,
    }
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(row) + "\n" + json.dumps(row | change), encoding="utf-8")
    with pytest.raises(ValueError, match=rf"bad\.jsonl:2: .*{message}"):
        list(read_tape(path))
