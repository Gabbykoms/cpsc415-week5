# Intent: Receipt reader

## Goal
A program that takes one photo of a receipt, has a vision model read it into structured data (merchant, date, items with quantity and unit price, subtotal, discount, tax, total), and then checks in plain code that the numbers add up. When they do not, it reports the problem and by how much. It never corrects the numbers.

## Who it is for
Gabriel, who wants to track their spending. Today the receipts sit in a pocket or a drawer, and turning them into numbers means typing them in by hand. This program is the first piece: one receipt in, trustworthy data out. Adding up spending over a time period comes later.

## Constraints
- Reads one image at a time.
- The model only reads. All arithmetic is checked in code, with amounts compared in whole cents and exact to the cent. Any difference of 0.01 or more is a problem.
- Each problem says what was compared and the gap, e.g. "items sum to 12.50, subtotal says 13.00, off by 0.50".
- Output is the JSON for the receipt, including a `problems` list, plus one readable line such as `Mather Dining Hall · 2026-10-02 · $13.66 · OK` or `… · 2 problems`.
- Missing fields are `null`, not guessed. A date with no printed year is `null`. A missing subtotal or tax is `null`, and the checks that need it are skipped. For example, items are checked straight against the total.
- A reply from the model that is not usable JSON is a failed read, not a crash.
- Two vision models through OpenRouter, compared on the same five course receipts. No API key in the repository.

## Not in scope
- Tracking spending across many receipts or over a time period, and storing receipts.
- Bank statements and subscription emails (e.g. Spotify charges).
- Fixing or guessing numbers the receipt does not show.
- Reading card numbers, names, or other personal details.

## Success looks like
- On the five course receipts, the merchant, date, item count and total match `images/expected.json`, and the checker reports no problems.
- Given a receipt whose total is wrong, the program names the mismatch and the gap.
- The bake-sale receipt (no year, no subtotal, no tax) comes back with `date: null` and no false problems.

## Open questions
None. The discount is stored as a negative number, as printed (receipt-03: `-1.15`), so subtotal + discount + tax = total.

**Approved by:** Gabriel Koomson, 2026-12-22
