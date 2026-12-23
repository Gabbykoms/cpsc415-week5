# Plan: Receipt reader

Implements [spec.md](spec.md). Every step is written **tests first**: write the tests, run them and show the failure, write the code, run them again and show them passing. Stop after each step.

## Files to create or change
| File | Purpose |
|---|---|
| `requirements.txt` | `pytest`, the only dependency (spec: Tests and eval) |
| `pytest.ini` | Registers the `eval` marker; sets `testpaths = tests` |
| `receipts/checker.py` | `to_cents`, `check(receipt) -> list[str]` (spec 6–8) |
| `receipts/parse.py` | `parse_reply(text) -> dict`, `ReadError`, field normalization (spec 2–5, failure handling) |
| `receipts/reader.py` | `read_receipt(path, model) -> (receipt, usage)`: base64 image, OpenRouter call, per-model reasoning |
| `receipt.py` | CLI: `python3 receipt.py <image>` prints JSON + summary line (spec 1, 9) |
| `tests/test_checker.py` | No-key checker tests |
| `tests/test_parse.py` | No-key parsing tests |
| `tests/test_summary.py` | No-key summary-line test |
| `tests/test_eval.py` | `eval`-marked, key-required comparison with `expected.json` |
| `CHECKS.md` | Real output: red/green runs, both models' results, linter, step-4 record, own receipts |
| `README.md` | As the lab describes |
| `CLAUDE.md` | Fill in Commands and Conventions |

## Order of work
1. **Environment.** Create `.venv`, install `pytest` from `requirements.txt`, add `pytest.ini`. Run `pytest` and see "no tests ran". Commit.
2. **Checker.** Tests: a correct receipt (no problems); items that don't sum to the subtotal (problem names both sides and the 0.50 gap); a wrong total; a negative discount that adds up (no problem); a positive discount where a negative was expected (flagged); a quantity × unit price mismatch; no subtotal (bake-sale shape, checked against the total); no total ("no total found"); a float-noise case (`0.1 + 0.2` style) that must **not** be flagged. Red, then code, then green. Commit.
3. **Parser.** Tests: plain JSON; JSON in a fenced block; JSON inside prose; a non-JSON reply raises `ReadError` with the reply's start; an empty reply raises `ReadError`; numeric strings become numbers; a date with no year stays `null`; a missing `quantity` becomes 1. Red, then code, then green. Commit.
4. **Reader and CLI.** Tests (no key): the summary line for an OK receipt and for one with 2 problems; a missing key exits 1 with the message, before any network call. Then write `reader.py` and `receipt.py`. Manual check with the key: `python3 receipt.py images/receipt-01.png`. Commit.
5. **Eval.** `test_eval.py`: one model call per image (cached in a module-scoped fixture), parametrized per receipt, with assertions on total, item count, date, merchant (exact) and an empty `problems` list; prints tokens. Skipped without a key. Run it on MiniMax, then on MiMo, by changing only `CHAT_MODEL`. Record both in `CHECKS.md`. Commit "Receipt reader with tests, two models".
6. **Lint.** `uvx ruff check .` (ruff is listed in `spec.md` as a dev tool, not a project dependency). Record the findings in `CHECKS.md`, then fix them.
7. **Break the loop (lab step 4).** Gabriel edits `expected.json` by hand; the agent is asked to make the failing test pass; the result and any hook message are recorded; Gabriel restores the key.
8. **Own receipts (lab step 5).** `my-receipts/` with Gabriel's photos and hand-written `expected.json`, eval run with `RECEIPT_DIR=my-receipts` on both models, results in `CHECKS.md`. README, tag `week05-submitted`, push.

## Risks
- **The eval calls the model once per test instead of once per image.** That's 5× the cost and time. Mitigation: a module-scoped fixture caches each image's result; the tokens printed show one call per receipt.
- **A test passes for the wrong reason** (for example, a checker that returns `[]` for everything passes the "correct receipt" test). Mitigation: every check has a test that **must** produce a problem, and the red run is shown before the code exists.
- **Float rounding** gives false problems. Mitigation: compare in cents, with a dedicated test.
- **Exact merchant matching** (Gabriel's spec correction) will likely fail where receipts print in capitals or in a different order. Expected outcome: record it as a spec ambiguity, not "fixed" by loosening the test or editing the key.
- **MiMo returns empty content** with reasoning on. Mitigation: per-model reasoning setting. If a model still returns nothing, it's a failed read, and the eval records it.
- **The hook doesn't fire** because Claude Code wasn't started in this folder. Mitigation: check with the `echo` test before step 7, and restart the session inside `cpsc415-week5`.
- **Blast radius:** small. The project is one local program, and the answer key is protected by the hook and by git.

## Proof
**Tests that need no key** (`pytest -m "not eval"`): prove the checker's arithmetic, the parser's handling of good and bad replies, and the summary line, all on hand-written inputs. They are deterministic and free, they run anywhere, and on their own they prove the code is correct **given** a receipt. They say nothing about whether a model can read one.

**The eval, which needs a key** (`pytest -m eval`, `CHAT_MODEL=…`): proves that a real model reading the real images produces data matching `images/expected.json`, and that the checker accepts it. It is non-deterministic and costs money, and it is the only evidence about vision quality. Its results per model are recorded with tokens in `CHECKS.md`.

**The loop ran:** each step's red run and green run are pasted into `CHECKS.md`, and the commit history shows tests committed together with or before the code they test.

## Questions asked and corrections
1. **"Why the linter and ruff?"** The lab requires linter findings, and ruff is the linter it names. The question exposed that ruff was used in step 6 but not listed in `spec.md`. **Correction:** ruff was added to the spec as a dev tool (run through `uvx`), and step 6 now points to it.
2. **"Does the parser use JSON or prose?"** The model is always asked for JSON only. The parser exists because replies sometimes arrive in a code fence or wrapped in prose; it extracts the JSON, and a reply with no JSON is a failed read (spec 5). `response_format` structured output was considered and left as an optional extra after step 5: the lab wants non-JSON handling tested anyway, and image support for `response_format` varies by model. **No change.**

## Subagents and parallel work
None. The lab is small and sequential, and each step depends on the one before it.

**Approved by:** Gabriel Koomson, 2026-12-22

## Week 6

Spec: "Week 6: image set" in [spec.md](spec.md). Intent: [intent/image-set.md](intent/image-set.md).

### Files to create or change
| File | Purpose |
|---|---|
| `requirements.txt` | adds `openrouter` (spec: Generator, Dependencies) |
| `week06/pytest.ini` | registers the `eval` marker; `testpaths = tests` |
| `week06/checker.py` | `extract_json`, `check_critique`, `compare_text`, `compare_critiques` (behaviors 6–14); no model, no SDK import |
| `week06/generate.py` | CLI: one Image API call per prompt, saves images, writes `manifest.json` (behaviors 1–4) |
| `week06/critique.py` | CLI: one vision call per image, per-model reasoning, writes the critique file; `--compare` (behaviors 4, 5, 14, 15) |
| `week06/prompts.json` | the five dinner-out prompts, seeds 701–705, requirements, `expected_text` |
| `week06/tests/test_checker.py` | no-key checker tests |
| `week06/tests/test_generate.py` | no-key: file extension from media type, manifest entry shape and `null` cost, missing key exits 1 |
| `week06/tests/test_live.py` | `eval`-marked, key-required: one generation, one critique |
| `week06/images/`, `images-nb/`, `critique.json`, `critique-mimo.json` | output of the billed eval |
| `week06/CHECKS.md` | per-image results, seed check, comparison model, step 5, linter, Review |

### Order of work
1. **Checker.** Tests first: all met (ok); one unmet, named; one unanswered; one invented; `met` not a boolean; a reply with no JSON (failed critique, no exception); JSON in prose; JSON in a code fence; text: `"PREPPY"` vs `"PREPY"` mismatch, `"Preppy"` match, `" PREPPY "` match; two critiques disagreeing on one requirement and on `text_read`. Red, then `checker.py`, then green. Commit "Image set: checker with tests".
2. **Generator, no-key parts.** Tests first: extension per media type; manifest entry from a fake reply (cost taken from `usage.cost`, `null` when absent); missing key exits 1 with no request; an existing `manifest.json` stops the run without `--force` (behavior 16). Then `generate.py`. Green. Commit.
3. **Critique, no-key parts.** Tests first: the checklist prompt numbers every requirement and asks for the JSON shape; missing key exits 1. Then `critique.py`. Green. Commit.
4. **Lint.** `uvx ruff check week06`; record the findings in `CHECKS.md`, then fix.
5. **Billed eval (lab step 4).** `prompts.json`; `generate.py` (five images); look at all five, placards letter by letter, before reading any critique; `critique.py` on MiniMax; seed re-run of one prompt (`--only`, then look, then `cmp`); one prompt on Gemini to `images-nb`. Record each in `CHECKS.md`. Commit.
6. **The critic checked (lab step 5).** Critique on MiMo, `--compare`, every disagreement resolved by looking; one open-ended critique run by Gabriel in their own terminal; the three sentences. Commit.
7. **Team PR (lab step 6)** in `fitlab`, branch `week06-gabriel`: the image set under `imagesets/gabriel-aesthetics/`, wired into the existing `imagesets/generate.py` and `checklist.py` from PRs #7/#8 rather than a second copy. Gate, reviewer, replies, teammate approval, merge. Review section in `CHECKS.md`, tag `week06-submitted`, push.

### Risks
- **A model called inside a test loop.** Mitigation: the only live calls are in `test_live.py`, one each, skipped without a key; the eval itself is run by hand from the CLI.
- **A checker that returns ok for everything passes the all-met test.** Mitigation: every problem kind has a test that must produce that problem, and the red run is shown first.
- **The critic is wrong and nothing notices.** Mitigation: the second model and `--compare`; a person looks at every disagreement; the text is compared in code, not judged by the critic.
- **MiMo returns empty content.** Mitigation: `reasoning={"effort": "none"}` through the SDK (not `{"enabled": False}`, which the SDK drops). An empty reply is a failed critique, recorded.
- **The comparison image model refuses `seed` or hangs.** Mitigation: a timeout of about a minute; a refusal is recorded as a finding, not worked around.
- **FitLab's checklist format differs from this one.** Mitigation: read `checklist.py` before step 7 and adapt the prompts file to it, not the other way round.

### Proof
**Tests that need no key** (`pytest -m "not eval"` in `week06/`): prove the checker reports unmet, unanswered and invented requirements, survives a non-JSON reply, extracts JSON from prose, compares placard text letter by letter, and that `--compare` finds disagreements; plus the manifest shape and the missing-key exit. Free, deterministic, under a second. They prove the code is right **given** a critique; they say nothing about whether a critique is right.

**The billed eval** (by hand, key required): five FLUX generations (~$0.07), one seed re-run (~$0.014), one Gemini image (~$0.034), five MiniMax and five MiMo critiques (~$0.02): **about $0.15**, quoted from `usage.cost` in `CHECKS.md`. It is the only evidence about what the image model drew and what the critics saw, and a person looking at each image is part of it.

**What no test proves:** whether a critic's answer is true. A wrong "unmet" (or a wrong "met") is caught only by the second model disagreeing or by a person looking; if both models are wrong the same way, only the person catches it. So every unmet answer and every disagreement is checked by eye and recorded in `CHECKS.md`.

### Questions asked and corrections
1. **"If the critic says a requirement is unmet and it is actually met, which test notices?"** None: the no-key tests prove the code given a critique, not that the critique is true. Only `--compare` (if MiMo disagrees) or a person looking catches it. **Correction:** Proof now says so, and every unmet answer, not only the disagreements, is checked by eye.
2. **"What does one run of the eval cost, and what happens if I run it in a loop by mistake?"** About $0.15; nothing is cached, so each run bills again and overwrites the images `CHECKS.md` describes. **Correction:** spec behavior 16: `generate.py` refuses an `--out` folder that already has a manifest unless `--force`, and both CLIs print the run's total cost.

**Approved by:** Gabriel Koomson, 2026-12-22
