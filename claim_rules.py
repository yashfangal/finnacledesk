"""Module 4: the claim decision, in plain Python. No AI call, no files, no database.

claim_decision.py (given) gathers everything this function needs and calls it.
"""

from datetime import date


def decide_claim(claim: dict, rules: dict, earlier_claims: list[dict], today: date) -> dict:
    """Decide one confirmed claim with three rules.

    claim: employee_id, grade (a text such as "3", or "" if unknown), vendor,
           expense_date (YYYY-MM-DD), amount (rupees, a number).
    rules: {"meal_limit": {"1": 1500.0, "2": 2000.0, "3": 2500.0}, "max_age_days": 30}
    earlier_claims: this employee's claims already on file, each with vendor and expense_date.
    today: the course's business date.

    The three rules, in this order:
    - FIN-001 meal limit: amount at or under the limit for the employee's grade passes.
    - FIN-003 deadline: an expense at most max_age_days old passes (30 days passes, 31 fails).
    - FIN-008 duplicate: refused if an earlier claim has the same vendor and date. Vendors match
      ignoring capitals and extra spaces ("Cafe  Aroma" is "CAFE AROMA"). Build a set of
      (vendor, date) pairs from earlier_claims, so each check is one lookup.

    Return {"decision": ..., "decided_by": ..., "checks": [...]}:
    - "refused" with decided_by "FIN-008" if a duplicate, else "FIN-003" if past the deadline;
    - "approved" with decided_by "AUTO-001" only if all three rules pass;
    - otherwise "manager_review" with decided_by "" (for example over the meal limit, or no
      limit known for the grade): anything not clearly fine goes to a person, never to approval.
    Each check is {"rule_id": ..., "name": ..., "checked": "<what was compared>", "passed": True/False}.
    """
    # Step 1: Parse expense_date from string to date object
    from datetime import date as date_type
    expense_date = date_type.fromisoformat(claim["expense_date"])
    
    # Step 2: Build duplicate detection set
    def normalize_vendor(vendor: str) -> str:
        """Normalize vendor: lowercase, collapse whitespace, strip."""
        return " ".join(vendor.lower().split())
    
    earlier_set = {
        (normalize_vendor(c["vendor"]), c["expense_date"])
        for c in earlier_claims
    }
    
    # Step 3: Apply FIN-001 (meal limit check)
    grade = claim["grade"]
    amount = float(claim["amount"])
    meal_limit = rules["meal_limit"].get(grade)
    
    if meal_limit is not None and amount <= meal_limit:
        fin001_passed = True
        fin001_checked = f"₹{amount:,.2f} against limit ₹{meal_limit:,.2f} for grade {grade}"
    elif meal_limit is not None:
        fin001_passed = False
        fin001_checked = f"₹{amount:,.2f} exceeds limit ₹{meal_limit:,.2f} for grade {grade}"
    else:
        fin001_passed = False
        fin001_checked = f"No meal limit found for grade '{grade}'"
    
    fin001_check = {
        "rule_id": "FIN-001",
        "name": f"Meal limit for grade {grade}" if grade else "Meal limit for grade",
        "checked": fin001_checked,
        "passed": fin001_passed
    }
    
    # Step 4: Apply FIN-003 (deadline check)
    age_days = (today - expense_date).days
    max_age_days = rules["max_age_days"]
    fin003_passed = age_days <= max_age_days
    
    fin003_check = {
        "rule_id": "FIN-003",
        "name": "Claim filed within deadline",
        "checked": f"{age_days} days old, deadline {max_age_days} days",
        "passed": fin003_passed
    }
    
    # Step 5: Apply FIN-008 (duplicate check)
    normalized_vendor = normalize_vendor(claim["vendor"])
    is_duplicate = (normalized_vendor, claim["expense_date"]) in earlier_set
    
    fin008_check = {
        "rule_id": "FIN-008",
        "name": "Not a duplicate claim",
        "checked": f"vendor '{claim['vendor']}' on {claim['expense_date']}",
        "passed": not is_duplicate
    }
    
    # Step 6: Collect all three checks in order
    checks = [fin001_check, fin003_check, fin008_check]
    
    # Step 7: Determine decision and decided_by
    if is_duplicate:
        decision = "refused"
        decided_by = "FIN-008"
    elif not fin003_passed:
        decision = "refused"
        decided_by = "FIN-003"
    elif not fin001_passed:
        decision = "manager_review"
        decided_by = ""
    else:
        # All three rules passed
        decision = "approved"
        decided_by = "AUTO-001"
    
    # Step 8: Return result dict
    return {
        "decision": decision,
        "decided_by": decided_by,
        "checks": checks
    }
