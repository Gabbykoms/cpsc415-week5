"""Checker tests: hand-written receipts, no model, no key (spec behaviors 6-8)."""
from receipts.checker import check


def item(name, line_total, quantity=1, unit_price=None):
    return {"name": name, "quantity": quantity, "unit_price": unit_price, "line_total": line_total}


def receipt(items, subtotal=None, discount=None, tax=None, total=None):
    return {"merchant": "Test", "date": None, "items": items,
            "subtotal": subtotal, "discount": discount, "tax": tax, "total": total}


def test_correct_receipt_has_no_problems():
    # receipt-01, Mather Dining Hall
    r = receipt([item("Chicken wrap", 7.49), item("Side salad", 3.25), item("Iced tea", 2.10)],
                subtotal=12.84, tax=0.82, total=13.66)
    assert check(r) == []


def test_items_not_matching_subtotal_reports_both_sides_and_gap():
    r = receipt([item("A", 7.50), item("B", 5.00)], subtotal=13.00, total=13.00)
    problems = check(r)
    assert len(problems) == 1
    assert "12.50" in problems[0] and "13.00" in problems[0] and "off by 0.50" in problems[0]


def test_wrong_total_reports_gap():
    r = receipt([item("Chicken wrap", 7.49), item("Side salad", 3.25), item("Iced tea", 2.10)],
                subtotal=12.84, tax=0.82, total=13.96)
    problems = check(r)
    assert len(problems) == 1
    assert "13.66" in problems[0] and "13.96" in problems[0] and "off by 0.30" in problems[0]


def test_negative_discount_that_adds_up_has_no_problems():
    # receipt-03, Long Walk Coffee
    r = receipt([item("Latte 12oz", 4.75), item("Croissant", 3.50), item("Americano", 3.25)],
                subtotal=11.50, discount=-1.15, tax=0.66, total=11.01)
    assert check(r) == []


def test_discount_with_wrong_sign_is_flagged():
    r = receipt([item("Latte 12oz", 4.75), item("Croissant", 3.50), item("Americano", 3.25)],
                subtotal=11.50, discount=1.15, tax=0.66, total=11.01)
    problems = check(r)
    assert len(problems) == 1
    assert "13.31" in problems[0] and "11.01" in problems[0] and "off by 2.30" in problems[0]


def test_quantity_times_unit_price_mismatch_is_flagged():
    r = receipt([item("Gel pen", 2.76, quantity=3, unit_price=0.89)], subtotal=2.76, total=2.76)
    problems = check(r)
    assert len(problems) == 1
    assert "Gel pen" in problems[0] and "2.67" in problems[0] and "2.76" in problems[0]


def test_no_subtotal_checks_items_against_total():
    # receipt-05, CS Club Bake Sale: no subtotal, no tax
    r = receipt([item("Brownie", 2.00), item("Cookies", 3.00, quantity=3), item("Lemonade", 1.50)],
                total=6.50)
    assert check(r) == []


def test_no_subtotal_and_wrong_total_is_flagged():
    r = receipt([item("Brownie", 2.00), item("Cookies", 3.00, quantity=3), item("Lemonade", 1.50)],
                total=7.00)
    problems = check(r)
    assert len(problems) == 1
    assert "6.50" in problems[0] and "7.00" in problems[0] and "off by 0.50" in problems[0]


def test_missing_total_is_a_problem():
    r = receipt([item("A", 1.00)], subtotal=1.00)
    assert check(r) == ["no total found"]


def test_float_noise_is_not_a_problem():
    # 0.1 + 0.2 == 0.30000000000000004 in floating point
    r = receipt([item("A", 0.10), item("B", 0.20)], subtotal=0.30, total=0.30)
    assert check(r) == []
