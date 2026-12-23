# Week 6 checks: image set, critique checked

Prompt family: one occasion (dinner out) in five aesthetics, seeds 701–705 ([intent](../intent/image-set.md), spec "Week 6: image set").

## Tests first

Each step's tests were committed red before the code (see `git log`).

| Step | Red (tests committed) | Green (code committed) |
|---|---|---|
| Checker | `ModuleNotFoundError: No module named 'checker'` — `Image set: checker tests (red)` | 16 passed in 0.01s — `Image set: checker with tests` |
| Generator | `ModuleNotFoundError: No module named 'generate'` — `Image set: generator tests (red)` | 27 passed in 0.02s — `Image set: generator with tests` |
| Critique | `ModuleNotFoundError: No module named 'critique'` — `Image set: critique tests (red)` | 33 passed in 0.02s — `Image set: critique with tests` |

## Linter

`uvx ruff check week06`, before fixing:

```
week06/critique.py:14:8: F401 [*] `sys` imported but unused
week06/tests/test_critique.py:2:1: I001 [*] Import block is un-sorted or un-formatted
week06/tests/test_generate.py:2:1: I001 [*] Import block is un-sorted or un-formatted
Found 3 errors.
```

- **F401** was real: `sys` was left over after `critique.py` started using `require_key` from `generate.py`. Removed.
- **I001** (x2) is cosmetic: ruff does not know `generate` and `critique` are local modules, so it groups them with `pytest`. Accepted its order.
- After `--fix`: `All checks passed!`, and the tests still pass (33 passed).

## Guard note

Step 0's check (`pip install openrouter` piped to the guard) was **allowed**, not refused as the lab expects. The guard checks whether the package name appears anywhere in `spec.md`, and the Week 5 spec already said "via OpenRouter" (the service). A substring match on the name is too loose; the install was held back by hand until the Week 6 spec named the SDK under Dependencies.
