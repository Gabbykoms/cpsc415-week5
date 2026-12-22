# Checks

Real output from each step. Red runs come from the commit before the code existed.

## Step 2: Checker

**Red** (commit `c5eee84`, `receipts/checker.py` a stub raising `NotImplementedError`):
```
$ .venv/bin/pytest tests/test_checker.py
FAILED tests/test_checker.py::test_correct_receipt_has_no_problems - NotImple...
FAILED tests/test_checker.py::test_items_not_matching_subtotal_reports_both_sides_and_gap
FAILED tests/test_checker.py::test_wrong_total_reports_gap - NotImplementedError
FAILED tests/test_checker.py::test_negative_discount_that_adds_up_has_no_problems
FAILED tests/test_checker.py::test_discount_with_wrong_sign_is_flagged - NotI...
FAILED tests/test_checker.py::test_quantity_times_unit_price_mismatch_is_flagged
FAILED tests/test_checker.py::test_no_subtotal_checks_items_against_total - N...
FAILED tests/test_checker.py::test_no_subtotal_and_wrong_total_is_flagged - N...
FAILED tests/test_checker.py::test_missing_total_is_a_problem - NotImplemente...
FAILED tests/test_checker.py::test_float_noise_is_not_a_problem - NotImplemen...
============================== 10 failed in 0.04s ==============================
```

**Green** (after writing `receipts/checker.py`):
```
$ .venv/bin/pytest tests/test_checker.py -v
tests/test_checker.py::test_correct_receipt_has_no_problems PASSED       [ 10%]
tests/test_checker.py::test_items_not_matching_subtotal_reports_both_sides_and_gap PASSED [ 20%]
tests/test_checker.py::test_wrong_total_reports_gap PASSED               [ 30%]
tests/test_checker.py::test_negative_discount_that_adds_up_has_no_problems PASSED [ 40%]
tests/test_checker.py::test_discount_with_wrong_sign_is_flagged PASSED   [ 50%]
tests/test_checker.py::test_quantity_times_unit_price_mismatch_is_flagged PASSED [ 60%]
tests/test_checker.py::test_no_subtotal_checks_items_against_total PASSED [ 70%]
tests/test_checker.py::test_no_subtotal_and_wrong_total_is_flagged PASSED [ 80%]
tests/test_checker.py::test_missing_total_is_a_problem PASSED            [ 90%]
tests/test_checker.py::test_float_noise_is_not_a_problem PASSED          [100%]
============================== 10 passed in 0.02s ==============================
```

Sample problem messages from the checker:
```
items sum to 12.50, subtotal says 13.00, off by 0.50
subtotal + discount + tax = 13.31, total says 11.01, off by 2.30
Gel pen: 3 x 0.89 = 2.67, line says 2.76, off by 0.09
items + discount + tax = 6.50, total says 7.00, off by 0.50
```
