"""Send one receipt image to a vision model through OpenRouter and parse the reply.

The reader does no arithmetic; that is the checker's job.
"""
import base64
import json
import mimetypes
import os
import urllib.error
import urllib.request

from receipts.parse import ReadError, parse_reply

DEFAULT_MODEL = "minimax/minimax-m3"
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"
# Same knob, opposite effect: MiniMax needs reasoning to read the faded date; MiMo spends
# its whole output budget thinking and returns nothing (weeks/05/setup.md).
REASONING_OFF = {"xiaomi/mimo-v2.6-flash"}
TIMEOUT = 60
MAX_TOKENS = 4000

PROMPT = """Read this receipt and reply with only a JSON object, no other text, in this shape:
{"merchant": string, "date": "YYYY-MM-DD" or null,
 "items": [{"name": string, "quantity": number, "unit_price": number or null, "line_total": number}],
 "subtotal": number or null, "discount": number or null, "tax": number or null, "total": number or null}
Rules:
- merchant: the business name in normal capitalization, as it would be written in a sentence
  (e.g. "Joe's Pizza Shop", not "JOE'S PIZZA SHOP"). Leave out addresses and slogans.
- One entry in items per printed item line. quantity is 1 unless the line prints a count.
- unit_price only if the receipt prints a per-unit price, otherwise null.
- date: convert to YYYY-MM-DD. If the year is not printed, date is null; never guess a year.
- discount is a negative number (e.g. -1.15), or null if there is none.
- Any value not printed on the receipt is null. Copy numbers exactly as printed; do not correct them."""


class ConfigError(Exception):
    pass


def build_request(image_path, model, reasoning=None):
    """reasoning: "on", "off", or None for the per-model default."""
    mime = mimetypes.guess_type(str(image_path))[0] or "image/png"
    with open(image_path, "rb") as f:
        data = base64.b64encode(f.read()).decode()
    body = {
        "model": model,
        "max_tokens": MAX_TOKENS,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{data}"}},
        ]}],
    }
    if reasoning is None and model in REASONING_OFF:
        reasoning = "off"
    if reasoning is not None:
        body["reasoning"] = {"enabled": reasoning == "on"}
    return body


def read_receipt(image_path, model=None):
    """Returns (receipt, usage). Raises ConfigError, ReadError, or OSError for the image."""
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise ConfigError("OPENROUTER_API_KEY is not set")
    model = model or os.environ.get("CHAT_MODEL") or DEFAULT_MODEL
    body = build_request(image_path, model, os.environ.get("CHAT_REASONING") or None)
    url = (os.environ.get("OPENROUTER_BASE_URL") or DEFAULT_BASE_URL).rstrip("/") + "/chat/completions"
    request = urllib.request.Request(url, data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
            reply = json.load(response)
    except urllib.error.HTTPError as e:
        raise ReadError(f"HTTP {e.code} from {model}: {e.read().decode(errors='replace')[:300]}") from None
    except (urllib.error.URLError, TimeoutError) as e:
        raise ReadError(f"request to {model} failed: {e}") from None

    choice = (reply.get("choices") or [{}])[0]
    content = (choice.get("message") or {}).get("content") or ""
    usage = reply.get("usage") or {}
    if not content.strip():
        raise ReadError(f"empty reply from {model} (finish_reason: {choice.get('finish_reason')})")
    return parse_reply(content), usage
