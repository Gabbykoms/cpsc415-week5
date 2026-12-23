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

## Image set (lab step 4)

`python3 generate.py prompts.json --out images` on `black-forest-labs/flux.2-klein-4b`, then `python3 critique.py images/manifest.json` on `minimax/minimax-m3`. I looked at all five images and read each placard letter by letter **before** reading the critiques.

| Image | Seed | Gen cost | Gen s | What I saw | Checker on MiniMax | Placard read | Match |
|---|---|---|---|---|---|---|---|
| minimalist | 701 | $0.014 | 17.2 | turtleneck, cream trousers, loafers; all met. The last "T" on the placard is two glyphs overlapping | ok | `MINIMALIST` | yes, but the critic tidied the mangled T |
| streetwear | 702 | $0.014 | 3.7 | hoodie, cargo pants, chunky sneakers; all met | ok | `STREETWEAR` | yes |
| preppy | 703 | $0.014 | 2.0 | blazer, striped shirt, chinos; **"PREPPY" printed twice**, on the placard and on the stand's base; no shoes | unmet: "The only text in the image is on the placard" | `PREPPY` | yes |
| vintage | 704 | $0.014 | 2.2 | suspenders, high-waisted pleated trousers; all met | ok | `VINTAGE` | yes |
| boho | 705 | $0.014 | 2.9 | fringed suede vest, patterned maxi skirt (reads close to a dress); all met | ok | `BOHO` | yes |

Generation $0.0700, critiques $0.0029 (about $0.0006 each, under 2 s). `minimalist` came back as `image/png`; the other four as `image/jpeg`. The manifest records each media type, so the critic was sent the right one.

### Seed check

`python3 generate.py prompts.json --out images-seed --only preppy` (seed 703 again, $0.014, 3.8 s).

- **Looking:** the same picture: same pose, clothes, framing, and the same doubled "PREPPY" on the stand's base.
- **`cmp images/preppy.jpg images-seed/preppy.jpg`:** `differ: char 24`; 164,081 vs 163,262 bytes.

So for FLUX.2 klein the seed fixes the picture, not the file. A test of reproducibility has to compare what is in the image (the checker's verdict, the placard read), not a hash of the bytes.

### Comparison image model

`--model google/gemini-3.1-flash-lite-image --only preppy`: **$0.03361975** from `usage.cost` (2.4x FLUX), 3.7 s, `image/jpeg`; it accepted `seed` and `aspect_ratio`. It met every requirement, and the critic agreed (`critique-nb.json`: ok, read `PREPPY`, $0.0005). It drew one placard on a wooden stand and added brown loafers, so it fixed the doubled text that FLUX produced on the same seed. The background is a textured wall and concrete floor rather than a plain light-grey studio; "plain studio" was in the prompt, not in the requirements, so the checker could not notice.
