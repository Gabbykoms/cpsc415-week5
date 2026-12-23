"""Generate an image set through OpenRouter's Image API and write a manifest.

    python3 generate.py prompts.json --out images            # needs OPENROUTER_API_KEY
    python3 generate.py prompts.json --out images-nb --model google/gemini-3.1-flash-lite-image --only preppy
    python3 generate.py prompts.json --out images-seed --only preppy     # the seed re-run

One billed call per prompt (spec, Week 6 behaviors 1-4, 16). The manifest records
prompt, seed, model, media type, file and the cost from the reply for every image.
"""
import argparse
import base64
import json
import os
import sys
import time
from pathlib import Path

DEFAULT_MODEL = "black-forest-labs/flux.2-klein-4b"
ASPECT_RATIO = "1:1"
EXT = {"image/jpeg": "jpg", "image/png": "png", "image/webp": "webp"}
DOTENV = Path(__file__).resolve().parents[1] / ".env"


def load_dotenv(path=None):
    """KEY=value lines from the repository's gitignored .env; real environment variables win."""
    path = path or DOTENV
    if path.exists():
        for line in path.read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                name, value = line.split("=", 1)
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


def require_key():
    """The key, or exit 1 with one line before any request is made (behavior 4)."""
    load_dotenv(DOTENV)
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        print("OPENROUTER_API_KEY is not set; this is a billed call. Nothing sent.", file=sys.stderr)
        raise SystemExit(1)
    return key


def make_client(key):
    # The one dependency, named in spec.md with its reason. Imported here so the
    # no-key path and the tests never need it.
    from openrouter import OpenRouter
    return OpenRouter(api_key=key)


def ext_for(media_type):
    return EXT.get(media_type, "bin")


def manifest_entry(prompt, model, file, media_type, usage, seconds):
    """One manifest row. Cost comes from the reply's usage.cost, or None; never estimated (behavior 3)."""
    return {**prompt, "model": model, "aspect_ratio": ASPECT_RATIO, "file": file,
            "media_type": media_type, "cost": getattr(usage, "cost", None), "seconds": round(seconds, 1)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("prompts", type=Path)
    ap.add_argument("--out", type=Path, default=Path("images"))
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--only", help="generate only the prompt with this name")
    ap.add_argument("--force", action="store_true", help="overwrite an existing manifest (re-bills)")
    args = ap.parse_args(argv)

    key = require_key()
    manifest_path = args.out / "manifest.json"
    if manifest_path.exists() and not args.force:
        print(f"{manifest_path} already exists; re-running bills again and overwrites the images. "
              "Use another --out, or --force.", file=sys.stderr)
        raise SystemExit(1)

    prompts = json.loads(args.prompts.read_text())
    if args.only:
        prompts = [p for p in prompts if p["name"] == args.only]
        if not prompts:
            print(f"no prompt named {args.only}", file=sys.stderr)
            raise SystemExit(1)

    client = make_client(key)
    args.out.mkdir(parents=True, exist_ok=True)
    manifest, total = [], 0.0
    for p in prompts:
        t0 = time.time()
        reply = client.images.generate(model=args.model, prompt=p["prompt"], seed=p["seed"],
                                       aspect_ratio=ASPECT_RATIO)
        item = reply.data[0]
        path = args.out / f"{p['name']}.{ext_for(item.media_type)}"
        path.write_bytes(base64.b64decode(item.b64_json))
        entry = manifest_entry(p, args.model, path.name, item.media_type, reply.usage, time.time() - t0)
        manifest.append(entry)
        total += entry["cost"] or 0.0
        print(f"{path}  {item.media_type}  seed={p['seed']}  ${entry['cost']}  {entry['seconds']}s")
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(manifest)} images, ${total:.4f} total, manifest in {manifest_path}")


if __name__ == "__main__":
    main()
