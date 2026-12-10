# Execution Plan: Module 4 — Claim Decision Engine

## Overview

This module implements `decide_claim()` in `claim_rules.py`. The function is pure Python: no external calls, all logic in one place, testable with simple unit tests. The work is one focused unit: fill in the function body with the three rules.

## Files to Change

### 1. `claim_rules.py` (modify)
Replace the `raise NotImplementedError()` line with the implementation:
- Parse the expense_date string to a date object
- Build a set of (normalized_vendor, expense_date) pairs from earlier_claims
- Apply FIN-001: check amount against meal_limit for the employee's grade
- Apply FIN-003: calculate age in days and check against max_age_days
- Apply FIN-008: check if (normalized_vendor, expense_date) is in the duplicate set
- Build the checks list with all three checks
- Determine decision and decided_by based on which rules passed
- Return the result dict

The function normalizes vendor names by converting to lowercase, collapsing multiple spaces to one, and stripping whitespace. Date parsing uses `datetime.date.fromisoformat()` for ISO format strings.

## Tests to Run

### 1. Module 4 unit tests
`uv run pytest tests/test_module4.py`

Verifies all three rules work correctly: boundary conditions (exactly at limit, exactly 30 days old), rule priority (duplicate wins over deadline), grade handling (known, unknown, over-limit), and check structure.

### 2. Full test suite
`uv run pytest`

Ensures the new code doesn't break earlier modules' functionality.

### 3. Integration test with ask.py
```
uv run ask.py --receipt receipts/RC-14.png --as E012
uv run ask.py "Yes, file it" --as E012
```

Tests the complete flow: receipt reading → employee files it → decide_claim() approves → system shows AUTO-001. Uses RC-14 (not RC-01, which the student will file in their own checks).

### 4. Code quality check
`uv run check.py`

Validates formatting, type hints, and style compliance.

## What Will Not Be Done

- No changes to `claim_decision.py`, `receipt_reader.py`, `receipt_flow.py`, `claims_store.py`, `handler.py`, or any other given files
- No changes to `tests/test_module4.py` (locked test file)
- No new features beyond the three rules (FIN-001, FIN-003, FIN-008)
- No additional validation or business logic (the given `claim_decision.py` already adds the desk's guardrails for AUTO-001)
- No database schema changes or data migrations

## Deliverable

One function: `decide_claim()` in `claim_rules.py`, approximately 50-60 lines including comments and the checks list construction.
