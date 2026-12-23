"""No-key tests for the critique CLI (spec, Week 6 behaviors 4-6, 14-16). Nothing here is billed."""
import json
from types import SimpleNamespace

import pytest

import critique
import generate

REQS = ["There is a faceless display mannequin, not a real person", "The mannequin wears a blazer"]


class FakeChat:
    """Stands in for client.chat; records each request and returns a canned reply."""

    def __init__(self, content):
        self.content, self.calls = content, []

    def send(self, **kwargs):
        self.calls.append(kwargs)
        message = SimpleNamespace(content=self.content)
        choice = SimpleNamespace(message=message, finish_reason="stop")
        usage = SimpleNamespace(prompt_tokens=900, completion_tokens=40, cost=0.0021)
        return SimpleNamespace(choices=[choice], usage=usage)


@pytest.fixture
def image_manifest(tmp_path):
    (tmp_path / "preppy.jpg").write_bytes(b"\xff\xd8not-really-a-jpeg")
    manifest = [{"name": "preppy", "prompt": "a prompt", "seed": 703, "requirements": REQS,
                 "expected_text": "PREPPY", "file": "preppy.jpg", "media_type": "image/jpeg"}]
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(manifest))
    return path


def test_checklist_prompt_numbers_every_requirement_and_asks_for_the_json_shape():
    text = critique.build_prompt(REQS)
    assert "1. There is a faceless display mannequin, not a real person" in text
    assert "2. The mannequin wears a blazer" in text
    assert '"answers"' in text and '"text_read"' in text and '"requirement"' in text


def test_missing_key_exits_1_before_any_request(monkeypatch, tmp_path, image_manifest, capsys):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(generate, "DOTENV", tmp_path / "missing.env")
    monkeypatch.setattr(critique, "make_client", lambda _k: pytest.fail("client created without a key"))
    with pytest.raises(SystemExit) as exit_info:
        critique.main([str(image_manifest), "--out", str(tmp_path / "c.json")])
    assert exit_info.value.code == 1
    assert "OPENROUTER_API_KEY is not set" in capsys.readouterr().err


def test_one_call_per_image_and_the_file_records_what_happened(image_manifest):
    chat = FakeChat('{"answers": [{"requirement": 1, "met": true}, {"requirement": 2, "met": false}], '
                    '"text_read": "PREPY"}')
    results = critique.critique_set(SimpleNamespace(chat=chat), "minimax/minimax-m3", image_manifest)
    assert len(chat.calls) == 1
    [r] = results
    assert r["name"] == "preppy" and r["model"] == "minimax/minimax-m3"
    assert r["cost"] == 0.0021 and "seconds" in r and r["raw"].startswith('{"answers"')
    assert r["check"]["unmet"] == ["The mannequin wears a blazer"]
    assert r["check"]["text_ok"] is False


def test_non_json_reply_is_recorded_as_a_failed_critique(image_manifest):
    chat = FakeChat("I'm sorry, I can't help with that image.")
    [r] = critique.critique_set(SimpleNamespace(chat=chat), "minimax/minimax-m3", image_manifest)
    assert r["parsed"] is None
    assert r["check"]["failed"] and not r["check"]["ok"]
    assert r["raw"] == "I'm sorry, I can't help with that image."


def test_mimo_gets_reasoning_off_in_the_sdk_form(image_manifest):
    chat = FakeChat('{"answers": [], "text_read": ""}')
    critique.critique_set(SimpleNamespace(chat=chat), "xiaomi/mimo-v2.6-flash", image_manifest)
    assert chat.calls[0]["reasoning"] == {"effort": "none"}


def test_compare_cli_needs_no_key_and_names_the_disagreement(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)

    def entry(met, text):
        return {"name": "preppy", "parsed": {"answers": [{"requirement": 1, "met": True},
                                                         {"requirement": 2, "met": met}], "text_read": text}}
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    a.write_text(json.dumps([entry(True, "PREPPY")]))
    b.write_text(json.dumps([entry(False, "PREPPY")]))
    critique.main(["--compare", str(a), str(b)])
    out = capsys.readouterr().out
    assert "preppy" in out and "requirement 2: True vs False" in out
    assert "1 image(s)" in out
