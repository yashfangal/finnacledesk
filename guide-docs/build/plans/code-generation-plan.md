# Code Generation Plan: Module 4 — Claim Decision Engine

## Steps

- [x] **Step 1:** Parse the expense_date from string to date object using `datetime.date.fromisoformat(claim["expense_date"])`. Store in a variable for reuse.

- [x] **Step 2:** Build the duplicate detection set. Iterate through earlier_claims, normalize each vendor (lowercase, collapse multiple spaces with `" ".join(vendor.split())`, which splits on any whitespace and rejoins with single spaces), create tuple (normalized_vendor, expense_date), add to a set.

- [x] **Step 3:** Apply FIN-001 (meal limit check). Get the employee's grade from `claim["grade"]`. Look up the limit in `rules["meal_limit"].get(grade)`. If limit exists and amount <= limit, the check passes; otherwise fails. Build the check dict with rule_id "FIN-001", name "Meal limit for grade {grade}", checked showing the amount vs limit comparison, and passed status.

- [x] **Step 4:** Apply FIN-003 (deadline check). Calculate age as `(today - expense_date).days`. Compare to `rules["max_age_days"]`. If age <= max_age_days, passes; otherwise fails. Build the check dict with rule_id "FIN-003", name "Claim filed within deadline", checked showing "{age} days old, deadline {max_age_days} days", and passed status.

- [x] **Step 5:** Apply FIN-008 (duplicate check). Normalize the current claim's vendor the same way as step 2. Check if (normalized_vendor, expense_date) exists in the duplicate set. If found, fails; otherwise passes. Build the check dict with rule_id "FIN-008", name "Not a duplicate claim", checked showing "vendor '{vendor}' on {expense_date}", and passed status.

- [x] **Step 6:** Collect all three check dicts into a checks list in order: FIN-001, FIN-003, FIN-008.

- [x] **Step 7:** Determine the decision and decided_by. Logic:
  - If FIN-008 failed (duplicate), return decision "refused" with decided_by "FIN-008"
  - Else if FIN-003 failed (deadline), return decision "refused" with decided_by "FIN-003"
  - Else if FIN-001 failed (over limit or no limit), return decision "manager_review" with decided_by ""
  - Else all three passed, return decision "approved" with decided_by "AUTO-001"

- [x] **Step 8:** Return the result dict with keys: decision, decided_by, checks.

- [x] **Step 9:** Run `uv run pytest tests/test_module4.py` to verify all 11 tests pass.

- [x] **Step 10:** Run `uv run pytest` to verify all tests including earlier modules pass.

- [x] **Step 11:** Run integration test: `uv run ask.py --receipt receipts/RC-14.png --as E012`, then `uv run ask.py "Yes, file it" --as E012`, verify output shows "Approved automatically (AUTO-001)".

- [x] **Step 12:** Run `uv run check.py` to verify code quality.

## Implementation Notes

- **Date parsing:** Use `datetime.date.fromisoformat()` which handles "YYYY-MM-DD" format directly.
- **Vendor normalization:** `" ".join(vendor.split())` splits on any whitespace (spaces, tabs, multiple spaces) and rejoins with single spaces. Apply `.lower().strip()` as well.
- **Check "checked" field:** Include concrete values like "₹2,500 against limit ₹2,500 for grade 3" to create an audit trail.
- **Guard against missing data:** Use `.get()` for dict lookups that might fail (like grade not in meal_limit).
