"""Turn a model's reply into a receipt dictionary (spec behaviors 2-5, failure handling).

A reply that holds no usable JSON is a failed read: ReadError, never a crash.
"""
import json
import re

FIELDS = ("merchant", "date", "items", "subtotal", "discount", "tax", "total")
AMOUNTS = ("subtotal", "discount", "tax", "total")
FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


class ReadError(Exception):
    pass


def extract_json(text):
    """Plain JSON, JSON in a ``` fence, or JSON inside prose (first { to last })."""
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    fenced = FENCE.search(text)
    if fenced:
        candidate = fenced.group(1)
    else:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ReadError(f"no JSON in reply: {text[:200]!r}")
        candidate = text[start:end + 1]
    try:
        return json.loads(candidate)
    except json.JSONDecodeError as e:
        raise ReadError(f"reply is not valid JSON ({e.msg}): {text[:200]!r}") from None


def to_number(value):
    """A number, or a numeric string like "$13.66"; anything else becomes None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, str):
        try:
            return float(value.replace("$", "").replace(",", "").strip())
        except ValueError:
            return None
    return None


def normalize_item(item):
    quantity = to_number(item.get("quantity"))
    return {
        "name": item.get("name"),
        "quantity": 1 if quantity is None else quantity,
        "unit_price": to_number(item.get("unit_price")),
        "line_total": to_number(item.get("line_total")),
    }


def parse_reply(text):
    if not text or not text.strip():
        raise ReadError("empty reply from the model")
    data = extract_json(text.strip())
    if not isinstance(data, dict):
        raise ReadError(f"reply JSON is not an object: {text[:200]!r}")

    receipt = {field: data.get(field) for field in FIELDS}
    for field in AMOUNTS:
        receipt[field] = to_number(receipt[field])
    receipt["date"] = receipt["date"] or None
    items = receipt["items"] if isinstance(receipt["items"], list) else []
    receipt["items"] = [normalize_item(item) for item in items if isinstance(item, dict)]
    return receipt
