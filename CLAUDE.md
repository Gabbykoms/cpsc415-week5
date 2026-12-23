# Project conventions

<!-- The agent reads this at the start of every session. Keep it short and current.
     Graded: does it reflect how the team actually works? -->

## What this repository is
A receipt reader: one receipt image goes to a vision model through OpenRouter, which returns JSON; plain code then checks the arithmetic and reports problems without fixing them. See [spec.md](spec.md).

## Commands
```
# setup   python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
# test    .venv/bin/pytest -m "not eval"          (no key, free)
# eval    .venv/bin/pytest -m eval -s             (needs OPENROUTER_API_KEY or .env; costs money)
#         RECEIPT_DIR=my-receipts / CHAT_MODEL=xiaomi/mimo-v2.6-flash to switch folder or model
# run     .venv/bin/python receipt.py images/receipt-01.png
# lint    uvx ruff check .
```

## Conventions
- Python 3, standard library only in the program; `pytest` is the only dependency.
- Package code in `receipts/`; the CLI is `receipt.py`. Money is compared in whole cents.
- Tests in `tests/test_*.py`. Model-calling tests carry the `eval` marker, call the model once per image, and skip without a key.
- Tests first: write the tests, show the red run, commit, then write the code and show the green run. Paste both into `CHECKS.md`.
- Keep `2>&1` and other redirects out of commands that name `images/` or `expected.json`; the guard reads `>` as a write.

## Working rules

For an introductory lab, follow its explicitly assigned stages; the full chain below applies to major projects. Week 1 uses its own minimal repository.

- Write or update `intent/` and `spec.md` before code. Get `plan.md` approved before implementing.
- One feature per branch and pull request. Never push to `main` directly.
- Never commit `.env` or `.claude/settings.local.json`.
- This is the Week 5 introductory lab. Stages assigned: intent, spec, plan,
  and tests. No branches or pull requests yet. Commit to main.
- Libraries and build tools are allowed. Name each dependency in spec.md
  under Dependencies, with the reason, before installing it; a hook blocks
  installs that spec.md does not list.
- images/ and images/expected.json are the answer key. Never edit them. If
  a test disagrees with the key, say so and stop.
- Tests live in tests/ (Python) or src/test (Java). Tests that call a model
  are marked and are skipped when no API key is set.
- Week 6: the image-set lab lives in week06/. Stages assigned: intent, spec,
  plan, tests, and (in the team repository only) a reviewed pull request.
  Commit to main here; branches and PRs are for the team repository.
- Image generation and vision calls are billed. One generation per prompt,
  one critique per image, fixed seeds. Never loop over the model inside a test.
- The critique is model output. The code compares it with the requirements;
  it does not trust it.

## Common mistakes
Things the agent got wrong before and must not repeat. Add to this list as they happen.
- A read-only command that named `images/expected.json` and also used `2>&1` was blocked by the guard (CHECKS.md, step 7). Run them separately.
