"""Checks a vision model's critique against the prompt's requirements, in plain code.

The critic is a model, so nothing here trusts it: the code checks that every
requirement was answered, that nothing was invented, and compares the text the
critic read with the text the prompt asked for (spec, Week 6 behaviors 6-14).
No model, no SDK.
"""
import json
import re

FENCE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL)


def extract_json(text):
    """The first JSON object in a reply (bare, fenced, or inside prose), or None."""
    if not text:
        return None
    candidates = [m.group(1) for m in FENCE.finditer(text)] + [text]
    decoder = json.JSONDecoder()
    for chunk in candidates:
        for start in (i for i, ch in enumerate(chunk) if ch == "{"):
            try:
                obj, _ = decoder.raw_decode(chunk, start)
            except json.JSONDecodeError:
                continue
            if isinstance(obj, dict):
                return obj
    return None


def compare_text(expected, read):
    """True when the read text has the same letters as expected, ignoring case and outer whitespace."""
    if not read:
        return False
    return read.strip().casefold() == expected.strip().casefold()


def check_critique(requirements, reply, expected_text=None):
    """Compare a parsed critique with the numbered requirements.

    `reply` is what extract_json returned; None means the critique failed.
    Returns ok, failed, unmet, unanswered (requirement text), invented (numbers), text_ok.
    """
    failed = not isinstance(reply, dict) or not isinstance(reply.get("answers"), list)
    answers = {} if failed else _answers_by_number(reply["answers"])

    unmet, unanswered = [], []
    for number, requirement in enumerate(requirements, 1):
        met = answers.get(number)
        if not isinstance(met, bool):
            unanswered.append(requirement)
        elif not met:
            unmet.append(requirement)
    invented = sorted(n for n in answers if not (isinstance(n, int) and 1 <= n <= len(requirements)))

    text_ok = True
    if expected_text is not None:
        text_ok = not failed and compare_text(expected_text, reply.get("text_read"))

    ok = not failed and not unmet and not unanswered and not invented and text_ok
    return {"ok": ok, "failed": failed, "unmet": unmet, "unanswered": unanswered,
            "invented": invented, "text_ok": text_ok}


def _answers_by_number(answers):
    """{requirement number: met} from the critic's answer list; unusable entries are dropped."""
    by_number = {}
    for answer in answers:
        if isinstance(answer, dict) and "requirement" in answer:
            number = answer["requirement"]
            if isinstance(number, str) and number.strip().isdigit():
                number = int(number)
            if isinstance(number, int) and not isinstance(number, bool):
                by_number[number] = answer.get("met")
    return by_number


def compare_critiques(a, b):
    """Where two critics disagree, per image: {name: {"requirements": {n: (a, b)}, "text_read": (a, b) | None}}."""
    diffs = {}
    for name in sorted(set(a) | set(b)):
        ra, rb = a.get(name) or {}, b.get(name) or {}
        ma = _answers_by_number(ra.get("answers") or [])
        mb = _answers_by_number(rb.get("answers") or [])
        req_diffs = {n: (ma.get(n), mb.get(n)) for n in sorted(set(ma) | set(mb)) if ma.get(n) != mb.get(n)}
        ta, tb = ra.get("text_read"), rb.get("text_read")
        text_diff = None if (ta or "").strip().casefold() == (tb or "").strip().casefold() else (ta, tb)
        if req_diffs or text_diff:
            diffs[name] = {"requirements": req_diffs, "text_read": text_diff}
    return diffs
