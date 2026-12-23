"""No-key tests for the checker (spec, Week 6 behaviors 6-14).

    cd week06 && python3 -m pytest -m "not eval" -v
"""
from checker import check_critique, compare_critiques, compare_text, extract_json

REQS = [
    "There is a faceless display mannequin, not a real person",
    "The only text in the image is on the placard",
    "The mannequin wears a blazer",
    "The mannequin wears a striped shirt",
]


def reply(*met, text="PREPPY"):
    return {"answers": [{"requirement": i, "met": m} for i, m in enumerate(met, 1)], "text_read": text}


# --- check_critique: behaviors 8-11, 13 ---

def test_all_met_and_text_matches_is_ok():
    result = check_critique(REQS, reply(True, True, True, True), expected_text="PREPPY")
    assert result["ok"]
    assert result["unmet"] == result["unanswered"] == result["invented"] == []
    assert result["text_ok"]


def test_unmet_requirement_is_reported_by_name():
    result = check_critique(REQS, reply(True, True, True, False), expected_text="PREPPY")
    assert not result["ok"]
    assert result["unmet"] == ["The mannequin wears a striped shirt"]


def test_unanswered_requirement_is_a_problem():
    partial = reply(True, True, True)  # nothing for requirement 4
    result = check_critique(REQS, partial, expected_text="PREPPY")
    assert not result["ok"]
    assert result["unanswered"] == ["The mannequin wears a striped shirt"]
    assert result["unmet"] == []


def test_invented_requirement_is_a_problem():
    r = reply(True, True, True, True)
    r["answers"].append({"requirement": 5, "met": True})
    result = check_critique(REQS, r, expected_text="PREPPY")
    assert not result["ok"]
    assert result["invented"] == [5]


def test_met_that_is_not_a_boolean_counts_as_unanswered():
    r = reply(True, True, True, True)
    r["answers"][2]["met"] = "yes"
    result = check_critique(REQS, r, expected_text="PREPPY")
    assert not result["ok"]
    assert result["unanswered"] == ["The mannequin wears a blazer"]


def test_text_mismatch_alone_makes_the_critique_not_ok():
    result = check_critique(REQS, reply(True, True, True, True, text="PREPY"), expected_text="PREPPY")
    assert not result["ok"]
    assert not result["text_ok"]
    assert result["unmet"] == result["unanswered"] == result["invented"] == []


# --- failed critiques and extraction: behaviors 6, 7 ---

def test_non_json_reply_is_a_failed_critique_not_a_crash():
    parsed = extract_json("Sorry, I can't see any image.")
    assert parsed is None
    result = check_critique(REQS, parsed, expected_text="PREPPY")
    assert not result["ok"]
    assert result["failed"]
    assert result["unanswered"] == REQS


def test_json_that_is_not_an_object_is_a_failed_critique():
    result = check_critique(REQS, extract_json("[true, true, true, true]"), expected_text="PREPPY")
    assert result["failed"]
    assert not result["ok"]


def test_json_inside_prose_is_extracted():
    text = 'Here is my answer: {"answers": [{"requirement": 1, "met": true}], "text_read": "BOHO"} Hope that helps.'
    assert extract_json(text) == {"answers": [{"requirement": 1, "met": True}], "text_read": "BOHO"}


def test_json_inside_a_code_fence_is_extracted():
    text = '```json\n{"answers": [], "text_read": "VINTAGE"}\n```'
    assert extract_json(text) == {"answers": [], "text_read": "VINTAGE"}


# --- text compared in code: behavior 12 ---

def test_misspelling_is_a_mismatch():
    assert not compare_text("PREPPY", "PREPY")


def test_case_is_ignored_but_letters_are_not():
    assert compare_text("PREPPY", "Preppy")
    assert compare_text("PREPPY", "  PREPPY \n")
    assert not compare_text("STREETWEAR", "STREETWAER")


def test_missing_text_read_is_a_mismatch():
    assert not compare_text("BOHO", None)
    assert not compare_text("BOHO", "")


# --- two critics compared: behavior 14 ---

def test_compare_finds_a_disagreement_on_one_requirement():
    a = {"preppy": reply(True, True, True, True)}
    b = {"preppy": reply(True, True, True, False)}
    diffs = compare_critiques(a, b)
    assert diffs == {"preppy": {"requirements": {4: (True, False)}, "text_read": None}}


def test_compare_finds_a_text_disagreement():
    a = {"boho": reply(True, True, True, True, text="BOHO")}
    b = {"boho": reply(True, True, True, True, text="B0HO")}
    assert compare_critiques(a, b) == {"boho": {"requirements": {}, "text_read": ("BOHO", "B0HO")}}


def test_compare_with_full_agreement_is_empty():
    a = {"boho": reply(True, True, True, True)}
    assert compare_critiques(a, a) == {}
