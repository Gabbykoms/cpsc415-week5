"""The one readable line printed after the JSON (spec behavior 9)."""


def summary(receipt):
    total = receipt.get("total")
    problems = len(receipt.get("problems") or [])
    status = "OK" if problems == 0 else f"{problems} problem{'s' if problems != 1 else ''}"
    return " · ".join([
        receipt.get("merchant") or "unknown merchant",
        receipt.get("date") or "no date",
        f"${total:.2f}" if total is not None else "no total",
        status,
    ])
