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
