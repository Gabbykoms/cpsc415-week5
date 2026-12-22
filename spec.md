# Spec: Receipt reader

## Intent
Implements [intent/receipts.md](intent/receipts.md): one receipt photo in, checked JSON out.

## Components

### Reader
- **What it does:** Sends one receipt image to a vision model via OpenRouter, asks for JSON in a fixed shape, and parses the reply into a receipt dictionary. It does no arithmetic.
- **Language:** Python 3. **Why:** continues Weeks 2–4, and the guard hook and lab examples are Python. HTTP, base64 and JSON are all in the standard library. Java with JUnit would work too, but it adds a Gradle build and a JSON library for a one-file program.
- **Model:** `minimax/minimax-m3` (class model), compared with `xiaomi/mimo-v2.6-flash` (cheaper) on the five course receipts. Chosen through `CHAT_MODEL`. **Reasoning is a per-model setting:** on for MiniMax, which needs it to read the faded date; off for MiMo, which otherwise spends its whole output budget thinking and returns empty content (`finish_reason: length`). It can be overridden with `CHAT_REASONING=on|off`. The comparison results go in `CHECKS.md`.
- **Interfaces:**
  - `python3 receipt.py <image>` prints the receipt JSON, then one summary line.
  - Env: `OPENROUTER_API_KEY` (required, never printed; may also come from a local, gitignored `.env`, with real environment variables taking precedence), `CHAT_MODEL` (default `minimax/minimax-m3`), `CHAT_REASONING` (optional override), `OPENROUTER_BASE_URL` (default `https://openrouter.ai/api/v1`).
  - Image sent as a base64 `data:` URL in an `image_url` content part.
- **Dependencies:** Python standard library only (`urllib.request`, `json`, `base64`, `os`, `sys`, `pathlib`, `re`, `argparse`).

### Checker
- **What it does:** Takes a receipt dictionary and returns a list of problems. Plain code, no model.
- **Language:** Python 3, same module family as the reader so tests can import both.
- **Model:** None. The checker exists so that the model's numbers are not trusted.
- **Interfaces:** `check(receipt) -> list[str]`. All amounts are converted to whole cents (`round(x * 100)`) before comparing.
- **Dependencies:** Standard library only.

### Tests and eval
- **No-key tests** (`tests/test_checker.py`, `tests/test_parse.py`): checker and JSON parsing on hand-written inputs.
- **Eval** (`tests/test_eval.py`, marked `eval`): calls the model **once per image** and compares with `expected.json`. Skipped when `OPENROUTER_API_KEY` is unset. Folder is chosen by `RECEIPT_DIR` (default `images`).
- **Dependencies:** `pytest`. **Why:** test discovery, `skipif` for the key, markers to separate the eval, and readable failure output. Writing it by hand with `unittest` is possible, but parametrizing over images and skipping are clumsier. Installed in `.venv`, listed in `requirements.txt`.
- **Dev tool:** `ruff`, run as `uvx ruff check .`. **Why:** the lab requires linter findings in `CHECKS.md`, and a linter reads every line, catching unused imports, undefined names and bare `except:` that tests only catch on paths they exercise. It's run through `uvx` and not installed in the project or listed in `requirements.txt`, because the program never imports it.

## Receipt JSON shape
```json
{
  "merchant": "Long Walk Coffee",
  "date": "2026-10-06",
  "items": [{"name": "Latte 12oz", "quantity": 1, "unit_price": 4.75, "line_total": 4.75}],
  "subtotal": 11.50,
  "discount": -1.15,
  "tax": 0.66,
  "total": 11.01,
  "problems": []
}
```
Any field not printed on the receipt is `null`. `quantity` defaults to 1 when not printed.

## Behavior
1. The reader returns the JSON shape above for an image. The prompt asks for the merchant in normal capitalization ("Joe's Pizza Shop", not "JOE'S PIZZA SHOP"), because the key is written that way and matching is exact. The example is deliberately not one of the course receipts.
2. The date is ISO `YYYY-MM-DD`. A two-digit year `26` means 2026. **If no year is printed, `date` is `null`**; the year is never guessed.
3. Each printed item line is one entry in `items`, however many units it covers (`2 x Blue book` is one item with `quantity: 2`).
4. The discount is stored as a **negative** number (or `null` if none). The total is checked as subtotal + discount + tax.
5. **A model reply that is not JSON is a failed read, not a crash.** The parser accepts JSON on its own, JSON in a ```` ``` ```` fence, or JSON inside prose (the first `{` to the matching last `}`). Anything else raises a `ReadError` with the first 200 characters of the reply, and the program exits 1 with that message.
6. The checker compares in whole cents, exact. Any difference of 1 cent or more is a problem.
7. Checks, each one run only when its inputs are present:
   - a. For each item with both `quantity` and `unit_price`: quantity × unit_price = line_total.
   - b. Sum of line totals = subtotal.
   - c. subtotal + discount + tax = total (a `null` discount or tax counts as 0).
   - d. If subtotal is `null`: sum of line totals + discount + tax = total.
   - e. A missing total is itself a problem: "no total found".
8. **An inconsistent receipt is reported with the discrepancy.** Each problem names both sides and the gap, e.g. `items sum to 12.50, subtotal says 13.00, off by 0.50`. The checker never changes the numbers.
9. The summary line is `<merchant> · <date or "no date"> · $<total> · OK` or `… · N problem(s)`.
10. The eval reads every image in `RECEIPT_DIR` and, per receipt, checks the following against `expected.json`: total (exact to the cent), number of items, date, merchant, and that `problems` is empty. Merchant must match the key **exactly** (same characters, same case). Where the receipt prints the name differently from the key (e.g. `Bake Sale - CS Club` vs `CS Club Bake Sale`, or all capitals), a mismatch is recorded in `CHECKS.md` as a spec ambiguity, not hidden by looser matching.
11. The eval prints tokens in and out per receipt from the response's `usage`.
12. `images/` and `images/expected.json` are never edited by the program or the agent.

## Failure handling
- **Missing key:** `receipt.py` exits 1 with "OPENROUTER_API_KEY is not set", and the eval tests are skipped, not failed.
- **Missing or unreadable image:** exits 1 before any API call.
- **HTTP error or timeout** (60 s, no automatic retry): exits 1 with the status and the API's error message, never the key.
- **Empty content** (e.g. `finish_reason: length`): treated as a failed read, with the finish reason in the message.
- **Non-JSON reply:** behavior 5.
- **JSON missing fields or with wrong types** (e.g. total as `"13.66"` text): numeric strings are converted; anything unconvertible becomes `null`, and the checker then reports what it could not check.

## Cost estimate
OpenRouter prices, checked 2026-12-22: MiniMax M3 $0.30 / $1.20 per million tokens in / out; MiMo v2.6 Flash $0.14 / $0.28.
One receipt is about 800 tokens in and 300–500 out (more with reasoning on): about **$0.0008** on MiniMax and **$0.0002** on MiMo. A full eval run on both models (10 calls) costs about half a cent. Twenty runs during development plus your own receipts come to well under **$0.25**. Actual usage is recorded in `CHECKS.md`.

## Out of scope
From the intent: totals across receipts or over time, storing receipts, bank statements, subscription emails, fixing numbers, and reading personal details. In addition: no web UI, no OCR library (the vision model does the reading), no automatic retries, and no `response_format` JSON schema (possible later; the parser handles prose).

## Review
- **Student correction:** Gabriel changed the eval's merchant match from "same words in any order" to an exact match, so that name differences between the receipt and the key show up as findings instead of being hidden.
- **Approved by:** Gabriel Koomson, 2026-12-22
