# Intent: Image set with checked critique

## Goal
A program that generates five outfit images from one prompt family with an image model, sends each image to a vision model with a yes/no checklist made from that prompt's requirements, and checks the answers in plain code. The critique is model output and may be wrong; the program makes that visible instead of trusting it.

## Who it is for
FitLab, the Team Project 1 outfit studio (Gabriel, Nadia, Patrick). FitLab lets the user pick an aesthetic, but neither existing image set (Nadia's, Patrick's occasions) tests whether the image model actually draws the aesthetic asked for. Today a critique is read and believed; nothing checks the critic.

## The prompt family
One occasion, **dinner out**, in five aesthetics. Fixed in every prompt: a faceless smooth grey display mannequin, a plain light-grey studio with no people, aspect 1:1, and a small white placard on a stand beside the mannequin reading the aesthetic in bold black capitals.

| # | Seed | Aesthetic (placard text) | Outfit | Requirements 3 and 4 |
|---|---|---|---|---|
| 1 | 701 | MINIMALIST | black turtleneck, cream trousers, black loafers | wears a turtleneck; no visible pattern or logo on the clothing |
| 2 | 702 | STREETWEAR | oversized hoodie, cargo pants, chunky sneakers | wears a hoodie; wears chunky sneakers |
| 3 | 703 | PREPPY | navy blazer, striped button-down shirt, chinos | wears a blazer; wears a striped shirt |
| 4 | 704 | VINTAGE | high-waisted pleated trousers, tucked-in shirt, suspenders | wears suspenders; wears high-waisted trousers |
| 5 | 705 | BOHO | flowy patterned maxi skirt, fringed suede vest | wears a maxi skirt; there is fringe on the clothing |

Requirements 1 and 2 on every image: "There is a faceless display mannequin, not a real person" and "The only text in the image is on the placard". The expected text is the placard word, exactly as in the table.

## Constraints
- Image model `black-forest-labs/flux.2-klein-4b` through the OpenRouter Image API and the `openrouter` SDK; one comparison image model for one prompt.
- One generation per prompt, one critique per image, fixed seeds. The full eval should cost about $0.15.
- The manifest records prompt, seed, model, media type and the cost from the reply for each image.
- The checker reports, per image: unmet requirements, requirements the critic did not answer, and requirements the critic invented. A critique that is not JSON is a failed critique, not a crash.
- The placard text is compared in code against the expected text, exactly; the critic only reports what it reads.
- A second vision model critiques the same images, and the two critiques are compared in code.
- Tests that need no key cover every checker case; tests that call a model are skipped without a key. No API key in the repository.

## Not in scope
- Wiring into FitLab's web app; that is the team PR (lab step 6).
- Retries, scoring, or regenerating images that fail.
- Judging whether an outfit is stylish; only the yes/no requirements.

## Success looks like
- Five images and `manifest.json` with a real cost per image, and the seed re-run recorded.
- For each image, the checker's verdict (ok, or which requirement is unmet, missing or invented) and whether the placard read matched.
- Every disagreement between the two vision models recorded with what a person saw in the image.

## Open questions
None.

**Approved by:** Gabriel Koomson, 2026-12-22
