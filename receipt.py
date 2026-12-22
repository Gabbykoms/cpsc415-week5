"""Read one receipt image: print its checked JSON, then one summary line.

    python3 receipt.py images/receipt-01.png
"""
import argparse
import json
import os
import sys
from pathlib import Path

from receipts.checker import check
from receipts.parse import ReadError
from receipts.reader import ConfigError, read_receipt
from receipts.summary import summary


def load_dotenv(path=Path(__file__).parent / ".env"):
    """KEY=value lines from a local .env (gitignored); real environment variables win."""
    if path.exists():
        for line in path.read_text().splitlines():
            name, sep, value = line.strip().partition("=")
            if sep and not name.startswith("#"):
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


load_dotenv()


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read a receipt image into checked JSON.")
    parser.add_argument("image")
    args = parser.parse_args(argv)

    if not os.environ.get("OPENROUTER_API_KEY"):
        print("OPENROUTER_API_KEY is not set", file=sys.stderr)
        return 1
    if not Path(args.image).is_file():
        print(f"no such image: {args.image}", file=sys.stderr)
        return 1
    try:
        receipt, usage = read_receipt(args.image)
    except (ConfigError, ReadError) as e:
        print(f"failed read: {e}", file=sys.stderr)
        return 1

    receipt["problems"] = check(receipt)
    print(json.dumps(receipt, indent=2))
    print(summary(receipt))
    print(f"tokens: {usage.get('prompt_tokens')} in, {usage.get('completion_tokens')} out", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
