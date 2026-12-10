"""Module 4: decide_claim. LOCKED: don't change this file; add your own tests in a new file.

decide_claim is plain Python, so these tests need no key, no files and no database.
"""

from datetime import date

from claim_rules import decide_claim

RULES = {"meal_limit": {"1": 1500.0, "2": 2000.0, "3": 2500.0}, "max_age_days": 30}
TODAY = date(2026, 12, 9)


def claim(amount=1200, expense_date="2026-12-07", vendor="Cafe Aroma", grade="3"):
    return {"employee_id": "E012", "grade": grade, "vendor": vendor, "expense_date": expense_date, "amount": amount}


def decide(c, earlier=()):
    return decide_claim(c, RULES, list(earlier), TODAY)


def test_a_claim_that_passes_all_three_rules_is_approved():
    result = decide(claim())
    assert (result["decision"], result["decided_by"]) == ("approved", "AUTO-001")
    assert [c["rule_id"] for c in result["checks"]] == ["FIN-001", "FIN-003", "FIN-008"]
    assert all(c["passed"] for c in result["checks"])


def test_exactly_at_the_meal_limit_passes():
    assert decide(claim(amount=2500))["decision"] == "approved"


def test_one_rupee_over_the_meal_limit_goes_to_the_manager_not_approval():
    result = decide(claim(amount=2501))
    assert (result["decision"], result["decided_by"]) == ("manager_review", "")
    assert not result["checks"][0]["passed"]


def test_the_limit_depends_on_the_grade():
    assert decide(claim(amount=1800, grade="1"))["decision"] == "manager_review"
    assert decide(claim(amount=1800, grade="2"))["decision"] == "approved"


def test_no_known_limit_for_the_grade_goes_to_the_manager():
    assert decide(claim(grade=""))["decision"] == "manager_review"


def test_thirty_days_old_passes():
    assert decide(claim(expense_date="2026-11-09"))["decision"] == "approved"


def test_thirty_one_days_old_is_refused_by_fin_003():
    result = decide(claim(expense_date="2026-11-08"))
    assert (result["decision"], result["decided_by"]) == ("refused", "FIN-003")


def test_a_duplicate_is_refused_by_fin_008():
    earlier = [{"vendor": "CAFE AROMA", "expense_date": "2026-12-07"}]
    result = decide(claim(vendor="Cafe  Aroma "), earlier)
    assert (result["decision"], result["decided_by"]) == ("refused", "FIN-008")


def test_same_vendor_on_another_day_is_not_a_duplicate():
    earlier = [{"vendor": "Cafe Aroma", "expense_date": "2026-12-02"}]
    assert decide(claim(), earlier)["decision"] == "approved"


def test_a_duplicate_wins_over_the_deadline():
    earlier = [{"vendor": "Cafe Aroma", "expense_date": "2026-11-01"}]
    assert decide(claim(expense_date="2026-11-01"), earlier)["decided_by"] == "FIN-008"


def test_each_check_says_what_was_compared():
    for check in decide(claim(amount=2600))["checks"]:
        assert check["checked"] and isinstance(check["passed"], bool)
