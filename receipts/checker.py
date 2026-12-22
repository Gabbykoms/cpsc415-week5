"""Arithmetic checks on a receipt dictionary. Plain code, no model (spec behaviors 6-8).

All amounts are compared in whole cents, exact. The checker reports problems; it never
changes the numbers.
"""


def to_cents(amount):
    """Dollars as a float or int -> whole cents, or None if the amount is missing."""
    if amount is None:
        return None
    return round(amount * 100)


def fmt(cents):
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def mismatch(what, expected, printed_as, printed):
    return f"{what} {fmt(expected)}, {printed_as} {fmt(printed)}, off by {fmt(abs(expected - printed))}"


def check(receipt):
    problems = []
    items = receipt.get("items") or []

    # a. quantity x unit price = line total, for each line that prints both
    for item in items:
        quantity, unit, line = item.get("quantity"), to_cents(item.get("unit_price")), to_cents(item.get("line_total"))
        if quantity is not None and unit is not None and line is not None:
            expected = round(quantity * unit)
            if expected != line:
                problems.append(mismatch(f"{item.get('name')}: {quantity} x {fmt(unit)} =", expected, "line says", line))

    line_totals = [to_cents(item.get("line_total")) for item in items]
    items_sum = sum(line_totals) if items and None not in line_totals else None
    subtotal = to_cents(receipt.get("subtotal"))
    discount = to_cents(receipt.get("discount")) or 0
    tax = to_cents(receipt.get("tax")) or 0
    total = to_cents(receipt.get("total"))

    # b. items add up to the subtotal
    if items_sum is not None and subtotal is not None and items_sum != subtotal:
        problems.append(mismatch("items sum to", items_sum, "subtotal says", subtotal))

    # e. a receipt with no total cannot be checked against one
    if total is None:
        problems.append("no total found")
        return problems

    # c. subtotal + discount + tax = total; d. with no subtotal, start from the items
    if subtotal is not None:
        expected = subtotal + discount + tax
        if expected != total:
            problems.append(mismatch("subtotal + discount + tax =", expected, "total says", total))
    elif items_sum is not None:
        expected = items_sum + discount + tax
        if expected != total:
            problems.append(mismatch("items + discount + tax =", expected, "total says", total))

    return problems
