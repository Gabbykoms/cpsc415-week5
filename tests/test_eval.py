"""Eval: real images, real model, compared with the answer key (spec behaviors 10-11).

Needs OPENROUTER_API_KEY (or .env); skipped without it. Calls the model once per image.
    CHAT_MODEL=xiaomi/mimo-v2.6-flash pytest -m eval -s
    RECEIPT_DIR=my-receipts pytest -m eval -s
"""
import json
import os
from pathlib import Path

import pytest

import receipt  # noqa: F401  loads .env before the key check below
from receipts.checker import check
from receipts.parse import ReadError
from receipts.reader import DEFAULT_MODEL, ConfigError, read_receipt

RECEIPT_DIR = Path(os.environ.get("RECEIPT_DIR", "images"))
EXPECTED = json.loads((RECEIPT_DIR / "expected.json").read_text())
IMAGES = sorted(p.name for p in RECEIPT_DIR.iterdir() if p.suffix.lower() in (".png", ".jpg", ".jpeg"))
MODEL = os.environ.get("CHAT_MODEL") or DEFAULT_MODEL

pytestmark = [
    pytest.mark.eval,
    pytest.mark.skipif(not os.environ.get("OPENROUTER_API_KEY"), reason="OPENROUTER_API_KEY not set"),
]

_reads = {}


def read(name):
    """One model call per image, shared by every test on that image."""
    if name not in _reads:
        try:
            r, usage = read_receipt(RECEIPT_DIR / name, MODEL)
            r["problems"] = check(r)
            _reads[name] = (r, usage, None)
            print(f"\n[{MODEL}] {name}: {usage.get('prompt_tokens')} in, {usage.get('completion_tokens')} out")
        except (ReadError, ConfigError, OSError) as e:
            _reads[name] = (None, {}, e)
            print(f"\n[{MODEL}] {name}: failed read: {e}")
    r, _, error = _reads[name]
    if error:
        pytest.fail(f"failed read: {error}")
    return r


@pytest.mark.parametrize("name", IMAGES)
def test_in_answer_key(name):
    assert name in EXPECTED, f"{name} has no entry in {RECEIPT_DIR}/expected.json"


@pytest.mark.parametrize("name", IMAGES)
def test_total(name):
    assert round(read(name)["total"] * 100) == round(EXPECTED[name]["total"] * 100)


@pytest.mark.parametrize("name", IMAGES)
def test_item_count(name):
    assert len(read(name)["items"]) == EXPECTED[name]["items"]


@pytest.mark.parametrize("name", IMAGES)
def test_date(name):
    assert read(name)["date"] == EXPECTED[name]["date"]


@pytest.mark.parametrize("name", IMAGES)
def test_merchant(name):
    assert read(name)["merchant"] == EXPECTED[name]["merchant"]


@pytest.mark.parametrize("name", IMAGES)
def test_no_problems(name):
    assert read(name)["problems"] == []
