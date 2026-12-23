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

## Week 6: image set

Intent: [intent/image-set.md](intent/image-set.md). Everything lives in `week06/`.

### Generator
- **What it does:** Reads `prompts.json` (five prompts, each with `name`, `prompt`, `seed`, `requirements`, `expected_text`), calls the OpenRouter Image API once per prompt, saves each image, and writes `<out>/manifest.json` with, per image: `name`, `prompt`, `seed`, `model`, `media_type`, `file`, `cost` (from `usage.cost` in the reply, not estimated), `seconds`, and the prompt's `requirements` and `expected_text`.
- **Language:** Python 3. **Why:** continues Weeks 2–5; the guard hook, the course examples and FitLab's backend are Python, so the code can move into the team repository unchanged.
- **Model:** `black-forest-labs/flux.2-klein-4b` (default; about $0.014 per image). **Comparison:** `google/gemini-3.1-flash-lite-image` (about $0.034 per 1:1 image, priced per image token, accepts `seed` and `aspect_ratio`, adds a SynthID watermark), run on one prompt with `--model`. Aspect ratio 1:1 for both.
- **Interfaces:** `python3 generate.py prompts.json --out images [--model M] [--only NAME]`. Env: `OPENROUTER_API_KEY`, from the environment or the gitignored `.env`.
- **Dependencies:** `openrouter` (the official OpenRouter Python SDK). **Why:** the Image API is a different endpoint and body from chat; `client.images.generate` builds it and returns typed `data[0].b64_json`, `media_type` and `usage.cost`, and `client.chat.send` covers the critique, so both calls share one client instead of two hand-built `urllib` requests. **What it hides:** its `reasoning` object has only `effort`, so reasoning is turned off with `{"effort": "none"}`, not `{"enabled": False}`. Installed in `.venv`, listed in `requirements.txt`.

### Critic-checker
- **What it does:** Sends each image in a manifest to a vision model with the prompt's requirements as a numbered yes/no checklist plus one narrow question ("read the text on the placard exactly as printed"), parses the JSON reply, and then, in plain code, checks the reply against the requirements. With `--compare A B`, reports where two critique files disagree. No model in the checking.
- **Language:** Python 3, same as the generator.
- **Model:** `minimax/minimax-m3` (critic; reasoning on). **Second model used to check it:** `xiaomi/mimo-v2.6-flash` (reasoning off, `{"effort": "none"}`).
- **Interfaces:** `python3 critique.py <manifest> [--model M] [--out critique.json]`; `python3 critique.py --compare A B`. Pure functions, importable by tests: `extract_json(text)`, `check_critique(requirements, reply)`, `compare_text(expected, read)`, `compare_critiques(a, b)`.
- **Dependencies:** `openrouter` (above).

### Tests
- **No-key tests** (`week06/tests/`): every checker behavior below on hand-written replies. Run in under a second.
- **Live tests** (marked `eval`): one generation and one critique, skipped when `OPENROUTER_API_KEY` is unset. Never call a model in a loop.
- **Dependencies:** `pytest` (above, Week 5). `ruff` run as `uvx ruff check week06`.

### Behaviors
1. The generator makes exactly one Image API call per prompt, with that prompt's seed and aspect ratio 1:1.
2. Each image is saved with the extension of its `media_type` (`image/jpeg` → `.jpg`, `image/png` → `.png`, `image/webp` → `.webp`).
3. The manifest records `cost` from `usage.cost` in the reply. If the reply has no cost, it records `null`; it never estimates.
4. With no key set, `generate.py` and `critique.py` print one line saying so and exit 1, before any request.
5. The critique prompt numbers the requirements and asks for JSON: `{"answers": [{"requirement": <number>, "met": true|false}], "text_read": "<text exactly as printed>"}`.
6. A critique with no JSON object in it is a **failed critique**: recorded with the raw reply and counted as a failure, never a crash.
7. JSON inside prose or a code fence is extracted and used.
8. A requirement the critic said is not met is reported as **unmet**, naming the requirement.
9. A requirement the critic did not answer is reported as **unanswered** and counts as a problem.
10. An answer for a requirement number that was not asked is reported as **invented** and counts as a problem.
11. An answer whose `met` is not a boolean is treated as unanswered.
12. **Expected text is compared in code**, not by the critic: `text_read` must equal `expected_text` after trimming outer whitespace, ignoring case; every letter must match. `"PREPPY"` against `"PREPY"` is a mismatch; `"Preppy"` is a match, because a critic reporting capitals in lowercase is not a misspelling.
13. A critique is **ok** only when every requirement is answered and met, nothing is invented, and the text matches.
14. `--compare` lists, per image, each requirement where the two critics gave different answers, and any difference in `text_read`.
15. The critique file records, per image, the model, the raw reply, the parsed answers, the problems, the cost and the seconds.
16. `generate.py` refuses to write into an `--out` folder that already holds a `manifest.json` unless `--force` is given, and both CLIs print the run's total cost at the end, so an accidental re-run neither re-bills silently nor overwrites the images `CHECKS.md` describes.

### Cost estimate
Five FLUX images ≈ $0.07, one seed re-run ≈ $0.014, one comparison image ≈ $0.034, ten critiques (two models) ≈ $0.02. About **$0.15** for the whole eval. Running it in a loop multiplies that per run.

### Review
- **Student correction:** Gabriel changed the placard comparison (behavior 12) from exact case to case-insensitive, so a critic that writes the capitals in lowercase is not counted as a misread; spelling still has to match letter for letter.
- **Plan question (cost in a loop):** added behavior 16.
- **Approved by:** Gabriel Koomson, 2026-12-22
