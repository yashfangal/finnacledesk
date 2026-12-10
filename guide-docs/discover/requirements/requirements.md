# Requirements: Module 4 — Claim Decision Engine

## Goal

Implement `decide_claim()` in `claim_rules.py`: a pure Python function that applies three financial rules to decide whether an expense claim is approved, refused, or needs manager review. The function must be deterministic, testable, and impossible to manipulate through receipt text.

## Functional Requirements

### FR-1: Apply meal limit by employee grade (FIN-001)
Check the claim amount against the meal limit for the employee's grade from the rules dict. A claim at or under the limit passes; over the limit goes to manager review. If no limit exists for the grade (empty string or missing key), route to manager review.

**Test:** `test_exactly_at_the_meal_limit_passes()`, `test_one_rupee_over_the_meal_limit_goes_to_the_manager_not_approval()`, `test_the_limit_depends_on_the_grade()`, `test_no_known_limit_for_the_grade_goes_to_the_manager()`

### FR-2: Enforce 30-day deadline (FIN-003)
Calculate claim age as calendar days from expense_date to today using date objects, not strings. Claims at most `max_age_days` old pass (30 days passes), older claims are refused with decided_by "FIN-003".

**Test:** `test_thirty_days_old_passes()`, `test_thirty_one_days_old_is_refused_by_fin_003()`

### FR-3: Detect duplicate claims (FIN-008)
Build a set of (normalized_vendor, expense_date) tuples from earlier_claims once at function start. Normalize vendors by converting to lowercase, collapsing multiple spaces to single space, and stripping. If the current claim's (vendor, date) pair exists in the set, refuse it with decided_by "FIN-008".

**Test:** `test_a_duplicate_is_refused_by_fin_008()`, `test_same_vendor_on_another_day_is_not_a_duplicate()`

### FR-4: Apply rules in priority order
Check in sequence: FIN-001, FIN-003, FIN-008. If FIN-008 finds a duplicate, return "refused" with "FIN-008" even if the claim also fails FIN-003. Only if all three rules pass, return "approved" with "AUTO-001".

**Test:** `test_a_duplicate_wins_over_the_deadline()`, `test_a_claim_that_passes_all_three_rules_is_approved()`

### FR-5: Return detailed check results
Return a dict with keys: `decision` ("approved", "refused", "manager_review"), `decided_by` (rule_id or ""), and `checks` (list of dicts). Each check has `rule_id`, `name`, `checked` (what was compared), and `passed` (bool).

**Test:** `test_each_check_says_what_was_compared()`

## Guardrails

**G-1: Pure function design**  
`decide_claim()` has no side effects: no file access, no database queries, no AI calls, no clock reading. Everything needed arrives as parameters. This makes the logic transparent, testable, and safe from external manipulation.  
**Enforcement:** Function signature accepts only (claim, rules, earlier_claims, today). Code review and tests verify no external calls.

**G-2: Safe default routing**  
Any unclear situation routes to "manager_review" with decided_by "", never to "approved". This includes: amount over limit, unknown grade, missing rule data, or any edge case not explicitly handled.  
**Enforcement:** Tests verify over-limit and unknown-grade scenarios go to manager review. Code never approves unless all three rules explicitly pass.

**G-3: Deterministic duplicate detection**  
Vendor matching uses a pre-built set for O(1) lookups, not sequential searches. Normalization is consistent: lowercase, collapse whitespace, strip. This ensures duplicate detection works identically regardless of earlier_claims list size.  
**Enforcement:** Set construction happens once before checks. Tests verify "CAFE AROMA" matches "Cafe  Aroma ".

**G-4: Date arithmetic, not string comparison**  
Parse expense_date strings to datetime.date objects before age calculation. This prevents errors like "2026-12-01" < "2026-11-30" in lexical comparison.  
**Enforcement:** Use `datetime.datetime.strptime(expense_date, "%Y-%m-%d").date()` or `datetime.date.fromisoformat(expense_date)`. Tests pass date boundaries.

**G-5: Traceable decisions**  
Every check records what was compared in the "checked" field: the actual values, not generic descriptions. This creates an audit trail showing exactly why a claim was approved, refused, or escalated.  
**Enforcement:** Test `test_each_check_says_what_was_compared()` verifies "checked" is non-empty. Code includes concrete values like "₹2,600 against limit ₹2,500".

## How Requirements Will Be Tested

1. **Unit tests in `tests/test_module4.py`:** Eleven locked tests cover all three rules, boundary conditions (exactly at limit, exactly 30 days), priority order (duplicate wins over deadline), grade handling (known, unknown, over-limit), and check structure.

2. **Integration test via `ask.py`:** File receipt RC-14 as employee E012 (grade 3), confirm with "Yes, file it", verify system approves automatically with AUTO-001.

3. **Full test suite:** `uv run pytest` must pass all tests including earlier modules, proving the new code doesn't break existing features.

4. **Code quality:** `uv run check.py` validates formatting, type hints, and style.
