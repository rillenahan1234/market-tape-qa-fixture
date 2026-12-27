from pathlib import Path

import pytest

from tape_qa.tape import read_tape


@pytest.fixture
def data_dir():
    return Path(__file__).resolve().parents[1] / "data"


@pytest.fixture
def regular(data_dir):
    return list(read_tape(data_dir / "regular_session.jsonl"))
