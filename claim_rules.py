"""Module 4: the claim decision, in plain Python. No AI call, no files, no database.

claim_decision.py (given) gathers everything this function needs and calls it.
"""

import re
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
    def key(vendor: str, day: str) -> tuple[str, str]:
        return re.sub(r"\s+", " ", vendor.strip()).lower(), day

    amount = float(claim["amount"])
    expense_date = date.fromisoformat(claim["expense_date"])
    limit = rules["meal_limit"].get(str(claim.get("grade") or ""))
    seen = {key(c["vendor"], c["expense_date"]) for c in earlier_claims}  # one lookup per claim

    age = (today - expense_date).days
    duplicate = key(claim["vendor"], claim["expense_date"]) in seen
    checks = [
        {"rule_id": "FIN-001", "name": "Meal within your grade's limit",
         "checked": f"₹{amount:,.0f} against the grade {claim.get('grade') or 'unknown'} limit of "
                    + (f"₹{limit:,.0f}" if limit is not None else "(none found)"),
         "passed": limit is not None and amount <= limit},
        {"rule_id": "FIN-003", "name": "Claimed within the deadline",
         "checked": f"{age} days old on {today.isoformat()}; the limit is {rules['max_age_days']} days",
         "passed": 0 <= age <= rules["max_age_days"]},
        {"rule_id": "FIN-008", "name": "Not already claimed",
         "checked": f"{claim['vendor']} on {claim['expense_date']}: " + ("already claimed" if duplicate else "no earlier claim"),
         "passed": not duplicate},
    ]
    if duplicate:
        return {"decision": "refused", "decided_by": "FIN-008", "checks": checks}
    if not checks[1]["passed"]:
        return {"decision": "refused", "decided_by": "FIN-003", "checks": checks}
    if checks[0]["passed"]:
        return {"decision": "approved", "decided_by": "AUTO-001", "checks": checks}
    return {"decision": "manager_review", "decided_by": "", "checks": checks}
