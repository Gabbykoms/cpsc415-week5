"""Reader request, summary line, and CLI failures: no model call, no key (spec behaviors 1, 9, failure handling)."""
import base64
import urllib.request

import pytest

import receipt as cli
from receipts.reader import build_request
from receipts.summary import summary

MATHER = {"merchant": "Mather Dining Hall", "date": "2026-10-02", "items": [], "total": 13.66}


def test_summary_ok():
    assert summary({**MATHER, "problems": []}) == "Mather Dining Hall · 2026-10-02 · $13.66 · OK"


def test_summary_counts_problems():
    r = {**MATHER, "problems": ["items sum to 12.50, subtotal says 13.00, off by 0.50", "no total found"]}
    assert summary(r) == "Mather Dining Hall · 2026-10-02 · $13.66 · 2 problems"


def test_summary_one_problem_and_no_date():
    r = {"merchant": "CS Club Bake Sale", "date": None, "total": 7.00, "problems": ["x"]}
    assert summary(r) == "CS Club Bake Sale · no date · $7.00 · 1 problem"


def test_request_sends_image_as_data_url():
    body = build_request("images/receipt-01.png", "minimax/minimax-m3")
    parts = body["messages"][0]["content"]
    image = next(p for p in parts if p["type"] == "image_url")["image_url"]["url"]
    assert image.startswith("data:image/png;base64,")
    with open("images/receipt-01.png", "rb") as f:
        assert image.split(",", 1)[1] == base64.b64encode(f.read()).decode()
    assert body["model"] == "minimax/minimax-m3"


def test_reasoning_is_off_for_mimo_and_left_on_for_minimax():
    assert build_request("images/receipt-01.png", "xiaomi/mimo-v2.6-flash")["reasoning"] == {"enabled": False}
    assert "reasoning" not in build_request("images/receipt-01.png", "minimax/minimax-m3")


def test_reasoning_override():
    body = build_request("images/receipt-01.png", "minimax/minimax-m3", reasoning="off")
    assert body["reasoning"] == {"enabled": False}
    body = build_request("images/receipt-01.png", "xiaomi/mimo-v2.6-flash", reasoning="on")
    assert body["reasoning"] == {"enabled": True}


@pytest.fixture
def no_network(monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("made a network call")
    monkeypatch.setattr(urllib.request, "urlopen", fail)


def test_missing_key_exits_1_before_any_call(monkeypatch, capsys, no_network):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert cli.main(["images/receipt-01.png"]) == 1
    assert "OPENROUTER_API_KEY is not set" in capsys.readouterr().err


def test_missing_image_exits_1_before_any_call(monkeypatch, capsys, no_network):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-not-a-real-key")
    assert cli.main(["images/no-such-receipt.png"]) == 1
    err = capsys.readouterr().err
    assert "no-such-receipt.png" in err and "test-not-a-real-key" not in err
