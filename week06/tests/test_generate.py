"""No-key tests for the generator (spec, Week 6 behaviors 1-4, 16). Nothing here is billed."""
import json
from types import SimpleNamespace

import pytest

import generate


@pytest.fixture
def no_key(monkeypatch, tmp_path):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setattr(generate, "DOTENV", tmp_path / "missing.env")


@pytest.fixture
def no_network(monkeypatch):
    def refuse(_key):
        raise AssertionError("a client was created; that would be a billed request")
    monkeypatch.setattr(generate, "make_client", refuse)


@pytest.fixture
def prompts_file(tmp_path):
    path = tmp_path / "prompts.json"
    path.write_text(json.dumps([{"name": "preppy", "prompt": "p", "seed": 703,
                                 "requirements": ["r1"], "expected_text": "PREPPY"}]))
    return path


@pytest.mark.parametrize("media_type, ext", [("image/jpeg", "jpg"), ("image/png", "png"),
                                             ("image/webp", "webp"), ("image/gif", "bin")])
def test_extension_follows_media_type(media_type, ext):
    assert generate.ext_for(media_type) == ext


def test_manifest_entry_takes_cost_from_the_reply():
    prompt = {"name": "boho", "prompt": "p", "seed": 705, "requirements": ["r1", "r2"], "expected_text": "BOHO"}
    entry = generate.manifest_entry(prompt, "m/x", "boho.jpg", "image/jpeg", SimpleNamespace(cost=0.0141), 3.24)
    assert entry == {"name": "boho", "prompt": "p", "seed": 705, "requirements": ["r1", "r2"],
                     "expected_text": "BOHO", "model": "m/x", "aspect_ratio": "1:1", "file": "boho.jpg",
                     "media_type": "image/jpeg", "cost": 0.0141, "seconds": 3.2}


@pytest.mark.parametrize("usage", [None, SimpleNamespace(), SimpleNamespace(cost=None)])
def test_manifest_cost_is_null_when_the_reply_has_none(usage):
    prompt = {"name": "boho", "prompt": "p", "seed": 705, "requirements": [], "expected_text": "BOHO"}
    assert generate.manifest_entry(prompt, "m/x", "boho.jpg", "image/jpeg", usage, 1.0)["cost"] is None


def test_missing_key_exits_1_before_any_request(no_key, no_network, prompts_file, tmp_path, capsys):
    with pytest.raises(SystemExit) as exit_info:
        generate.main([str(prompts_file), "--out", str(tmp_path / "images")])
    assert exit_info.value.code == 1
    assert "OPENROUTER_API_KEY is not set" in capsys.readouterr().err
    assert not (tmp_path / "images").exists()


def test_existing_manifest_stops_the_run_without_force(monkeypatch, no_network, prompts_file, tmp_path, capsys):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-not-a-key")
    out = tmp_path / "images"
    out.mkdir()
    (out / "manifest.json").write_text("[]")
    with pytest.raises(SystemExit) as exit_info:
        generate.main([str(prompts_file), "--out", str(out)])
    assert exit_info.value.code == 1
    assert "--force" in capsys.readouterr().err
    assert (out / "manifest.json").read_text() == "[]"


def test_one_call_per_prompt_with_its_seed_and_total_cost_printed(monkeypatch, prompts_file, tmp_path, capsys):
    calls = []

    class FakeImages:
        def generate(self, **kwargs):
            calls.append(kwargs)
            item = SimpleNamespace(b64_json="aGk=", media_type="image/png")
            return SimpleNamespace(data=[item], usage=SimpleNamespace(cost=0.014))

    monkeypatch.setenv("OPENROUTER_API_KEY", "test-not-a-key")
    monkeypatch.setattr(generate, "make_client", lambda _key: SimpleNamespace(images=FakeImages()))
    out = tmp_path / "images"
    generate.main([str(prompts_file), "--out", str(out)])

    assert calls == [{"model": generate.DEFAULT_MODEL, "prompt": "p", "seed": 703, "aspect_ratio": "1:1"}]
    assert (out / "preppy.png").read_bytes() == b"hi"
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest[0]["cost"] == 0.014 and manifest[0]["file"] == "preppy.png"
    assert "$0.0140 total" in capsys.readouterr().out
