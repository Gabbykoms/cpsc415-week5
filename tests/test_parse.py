"""Parser tests: hand-written model replies, no model, no key (spec behaviors 2-5, failure handling)."""
import pytest

from receipts.parse import ReadError, parse_reply

MATHER = ('{"merchant": "Mather Dining Hall", "date": "2026-10-02", '
          '"items": [{"name": "Chicken wrap", "quantity": 1, "unit_price": 7.49, "line_total": 7.49}], '
          '"subtotal": 12.84, "discount": null, "tax": 0.82, "total": 13.66}')


def assert_mather(r):
    assert r["merchant"] == "Mather Dining Hall"
    assert r["date"] == "2026-10-02"
    assert r["items"][0]["name"] == "Chicken wrap"
    assert r["subtotal"] == 12.84 and r["tax"] == 0.82 and r["total"] == 13.66
    assert r["discount"] is None


def test_plain_json():
    assert_mather(parse_reply(MATHER))


def test_json_in_code_fence():
    assert_mather(parse_reply(f"```json\n{MATHER}\n```"))


def test_json_inside_prose():
    assert_mather(parse_reply(f"Here is the data: {MATHER} Let me know if you need more."))


def test_reply_with_no_json_is_a_failed_read():
    with pytest.raises(ReadError) as e:
        parse_reply("Sorry, I can't read this image.")
    assert "Sorry, I can't read this image." in str(e.value)


def test_empty_reply_is_a_failed_read():
    with pytest.raises(ReadError, match="empty reply"):
        parse_reply("")


def test_broken_json_is_a_failed_read_not_a_crash():
    with pytest.raises(ReadError):
        parse_reply('{"merchant": "Mather", "total": }')


def test_numbers_as_text_are_converted():
    r = parse_reply('{"merchant": "M", "tax": "$0.82", "total": "13.66"}')
    assert r["tax"] == 0.82 and r["total"] == 13.66


def test_unconvertible_number_becomes_null():
    r = parse_reply('{"merchant": "M", "tax": "N/A", "total": 1.00}')
    assert r["tax"] is None


def test_missing_year_date_stays_null():
    r = parse_reply('{"merchant": "CS Club Bake Sale", "date": null, "total": 6.50}')
    assert r["date"] is None


def test_missing_quantity_becomes_one():
    r = parse_reply('{"merchant": "M", "items": [{"name": "Brownie", "line_total": 2.00}], "total": 2.00}')
    assert r["items"][0]["quantity"] == 1


def test_missing_fields_are_present_as_null():
    r = parse_reply('{"merchant": "M", "total": 1.00}')
    for field in ("date", "subtotal", "discount", "tax"):
        assert field in r and r[field] is None
    assert r["items"] == []
