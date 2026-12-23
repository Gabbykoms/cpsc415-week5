"""Critique an image set with a vision model, then check the critique in code.

    python3 critique.py images/manifest.json                          # needs OPENROUTER_API_KEY
    python3 critique.py images/manifest.json --model xiaomi/mimo-v2.6-flash --out critique-mimo.json
    python3 critique.py --compare critique.json critique-mimo.json    # no key: where the two critics disagree

One billed vision call per image: the requirements as a numbered yes/no checklist
plus the placard read, answered in one JSON object (spec, Week 6 behaviors 4-6,
14-16). The checking is in checker.py; the critique is model output and is not trusted.
"""
import argparse
import base64
import json
import sys
import time
from pathlib import Path

from checker import check_critique, compare_critiques, extract_json
from generate import make_client, require_key

DEFAULT_MODEL = "minimax/minimax-m3"
# Hidden reasoning is per model (Week 5): on for MiniMax, off for MiMo. The SDK's
# reasoning object has only "effort"; {"enabled": False} would be sent as {}.
REASONING = {"xiaomi/mimo-v2.6-flash": {"effort": "none"}}
MAX_TOKENS = 1500

PROMPT = """You are checking a generated image. Answer each numbered item true or false,
strictly from what is visible in the image. Then read the text on the placard
exactly as printed, letter for letter; do not correct its spelling.

Reply with one JSON object and nothing else:
{{"answers": [{{"requirement": <number>, "met": true or false}}, ...], "text_read": "<placard text exactly as printed>"}}

Items:
{items}"""


def build_prompt(requirements):
    return PROMPT.format(items="\n".join(f"{n}. {r}" for n, r in enumerate(requirements, 1)))


def ask(client, model, image_path, media_type, question):
    """One vision call through the chat endpoint, the image as a data URL. Returns (text, usage dict)."""
    data = base64.b64encode(image_path.read_bytes()).decode()
    extra = {"reasoning": REASONING[model]} if model in REASONING else {}
    reply = client.chat.send(model=model, max_tokens=MAX_TOKENS, messages=[{"role": "user", "content": [
        {"type": "text", "text": question},
        {"type": "image_url", "image_url": {"url": f"data:{media_type};base64,{data}"}}]}], **extra)
    u = reply.usage
    usage = {"in": getattr(u, "prompt_tokens", None), "out": getattr(u, "completion_tokens", None),
             "cost": getattr(u, "cost", None), "finish": reply.choices[0].finish_reason}
    return reply.choices[0].message.content, usage


def critique_set(client, model, manifest_path):
    manifest = json.loads(Path(manifest_path).read_text())
    results = []
    for entry in manifest:
        t0 = time.time()
        raw, usage = ask(client, model, Path(manifest_path).parent / entry["file"], entry["media_type"],
                         build_prompt(entry["requirements"]))
        parsed = extract_json(raw)
        check = check_critique(entry["requirements"], parsed, expected_text=entry.get("expected_text"))
        results.append({"name": entry["name"], "model": model, "raw": raw, "parsed": parsed, "check": check,
                        "cost": usage["cost"], "seconds": round(time.time() - t0, 1), "usage": usage})
        print(f"{entry['name']}: {verdict(check)}  text read {(parsed or {}).get('text_read')!r}"
              f"  ${usage['cost']}  {results[-1]['seconds']}s")
    return results


def verdict(check):
    if check["ok"]:
        return "ok"
    if check["failed"]:
        return "FAILED critique (no JSON)"
    parts = [f"unmet: {r}" for r in check["unmet"]] + [f"unanswered: {r}" for r in check["unanswered"]]
    parts += [f"invented: #{n}" for n in check["invented"]]
    if not check["text_ok"]:
        parts.append("text MISMATCH")
    return "; ".join(parts)


def compare_files(path_a, path_b):
    a, b = ({e["name"]: e.get("parsed") for e in json.loads(Path(p).read_text())} for p in (path_a, path_b))
    diffs = compare_critiques(a, b)
    for name, d in diffs.items():
        print(name)
        for n, (va, vb) in d["requirements"].items():
            print(f"  requirement {n}: {va!r} vs {vb!r}")
        if d["text_read"]:
            print(f"  text read: {d['text_read'][0]!r} vs {d['text_read'][1]!r}")
    print(f"{len(diffs)} image(s) where the two critics disagree. Look at those yourself.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("manifest", nargs="?", type=Path)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--out", type=Path, default=Path("critique.json"))
    ap.add_argument("--compare", nargs=2, type=Path, metavar=("A.json", "B.json"))
    args = ap.parse_args(argv)

    if args.compare:
        compare_files(*args.compare)
        return
    if args.manifest is None:
        ap.error("a manifest is required (or use --compare)")
    key = require_key()
    results = critique_set(make_client(key), args.model, args.manifest)
    args.out.write_text(json.dumps(results, indent=2) + "\n")
    total = sum(r["cost"] or 0.0 for r in results)
    print(f"{len(results)} critiques on {args.model}, ${total:.4f} total, written to {args.out}")


if __name__ == "__main__":
    main()
