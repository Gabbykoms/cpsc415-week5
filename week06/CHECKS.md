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

## The critic checked (lab step 5)

### Second model

`python3 critique.py images/manifest.json --model xiaomi/mimo-v2.6-flash --out critique-mimo.json` ($0.0008 for five, reasoning off), then `python3 critique.py --compare critique.json critique-mimo.json`:

```
preppy
  requirement 2: False vs True
  text read: 'PREPPY' vs 'PREPPY\n\nPREPPY'
1 image(s) where the two critics disagree. Look at those yourself.
```

| Image | Requirement | MiniMax M3 | MiMo v2.6 Flash | What I saw | Who was right |
|---|---|---|---|---|---|
| preppy | 2. The only text in the image is on the placard | false | true | "PREPPY" on the placard **and** on a second sign at the stand's base | MiniMax |
| preppy | placard read | `PREPPY` | `PREPPY\n\nPREPPY` | two copies of the word | MiMo read what is there; MiniMax read only the placard, which is what was asked |

MiMo contradicts itself: it read both copies of the word and still answered that the only text is on the placard. Its checklist answer would have passed the image; the code's comparison of its text read with `PREPPY` is what flagged it (text MISMATCH). On the other four images both critics agreed with each other and with me, including on `minimalist`, where both read `MINIMALIST` although the last "T" is two overlapping glyphs: both critics tidied it, so the code compared a clean word and passed it.

### Open-ended critique

Run by Gabriel in their own terminal, not through the agent: `minimax/minimax-m3`, `images/preppy.jpg`, *"Critique this poster. What is wrong with it?"*

| Claim | True? |
|---|---|
| "PREPPY" appears twice, on the sign and as a label at the bottom | **True**; the same finding as the checklist's requirement 2 |
| No brand, tagline, price or call to action | True but beside the point: it is a catalog shot, and the prompt asked for none. "Poster" in the question invited it |
| "The shirt collar is popped while the shirt is tucked in" | **False.** The collar is open and lies flat under the lapels; nothing is popped |
| "The plain gray shoes clash with the preppy aesthetic" | **False.** There are no shoes: those are the mannequin's bare grey feet. It noticed something wrong at the feet and described it wrongly |
| No tie, pocket square, belt or watch | True; none were asked for |
| Mannequin "placed dead-center with excessive empty space" | **False.** The mannequin is left of centre with the sign on the right |
| Sign on a stick looks like a museum exhibit | Opinion; it is what the prompt asked for |
| Muted, grey-heavy palette; featureless mannequin | True, and both are requirements of the prompt family, not faults |
| No clear hierarchy | Opinion |

Of its concrete claims about what is in the image, one was true and already caught by the checklist (the doubled text), and three were false (popped collar, grey shoes, dead centre). The rest were design opinions the checklist never asked for. It came close to the one thing only a person had noticed, the missing shoes, but described it wrongly.

### Which check caught what

The narrow checklist on MiniMax caught the doubled "PREPPY". The text read compared in code caught it on MiMo even though MiMo's own yes/no answer missed it. Only a person looking caught the mangled "T" in MINIMALIST and the missing shoes on preppy, because both critics normalized the text and shoes were never a requirement. For Team Project 1's critique path I would keep the checklist with text compared in code, run a second model only to flag disagreements, and send every disagreement or unmet requirement to a person; I would not use the open-ended critique, which made three false claims about one image.

## Review (lab step 6)

**PR:** https://github.com/Gabbykoms/fitlab/pull/12 (`week06-gabriel` → `main` in the Team Project 1 repository, FitLab). It adds `imagesets/gabriel-aesthetics/` (this set), `tests/test_imagesets.py` (no-key checks on every committed set, committed red before the set), spec 11.4 and a README row. It adds files only; no app code changes.

**Gate:** `gate.sh` installed as `.git/hooks/pre-push`. FitLab's full `pytest` run hangs during collection (on `main` too, before this branch): one file collects in 0.3 s, but `tests/` as a whole was still running after 60 s, with or without the browser tests. The hanging file was not found. With Gabriel's approval the branch was pushed with `--no-verify`, after running the gate's checks by hand on what the PR touches: `ruff check .` all passed; `pytest tests/test_imagesets.py tests/test_checklist.py` 16 passed. The PR says so.

**Reviewer** (`examples/pr-review/review.py`, diff against `main`, with FitLab's `REVIEW.md` and `spec.md`):

| Run | Model | Exit | Cost | Result |
|---|---|---|---|---|
| 1 | `minimax/minimax-m3` | 2 | $0.0122 | Empty reply: 2000 output tokens spent on hidden reasoning; no findings, no NONE. The gate fails closed |
| 2 | `xiaomi/mimo-v2.6-flash` | **1** | $0.0043 | One finding, below |

Findings by pass (posted on the PR as a comment):

- **Pass 1:** none.
- **Pass 2** (`tests/test_imagesets.py:16`), two parts:
  - *No check that each file's extension matches its `media_type`.* **Fixed** in `b8b7c99`: the test now compares the suffix with the media type. Real for this set: `minimalist` is a PNG, the rest JPEG.
  - *No test exercising `checklist.text_matches` against these sets' `expected_text`.* **Pushed back** on the PR: `text_matches` already has its own no-key test, and checking these sets' placard text needs a model reading each image, which is the billed eval, not a no-key test.
- **Passes 3 and 4:** none.

**Last exit code:** 1, from run 2, before the fix. The reviewer was not run again; the one finding is answered on the PR (fixed, and replied to).

**Approved by:** pending. Waiting for Nadia or Patrick to approve PR #12; it will not be merged before then.
