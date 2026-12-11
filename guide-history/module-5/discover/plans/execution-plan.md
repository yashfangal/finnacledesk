# Execution Plan: Module 5

## Files to Change

### `links.py`
The only file that changes. Fill in the four functions with their NotImplementedError placeholders:

1. **`sign(payload, key)`** — Import `hmac` and `hashlib`. Create HMAC-SHA256 of the UTF-8-encoded payload with the key, return as 64 lowercase hex characters using `.hexdigest()`.

2. **`make_token(claim_id, decision, expires_at, key)`** — Join the first three parameters with dots, call `sign()` on that string, return the four-part token.

3. **`check_token(token, key, now)`** — Parse and validate the token in this order:
   - Check for empty/whitespace: return `("invalid", "", "")`
   - Split by dots, verify exactly 4 parts
   - Parse and validate each part: claim_id matches `EXP-\d+`, decision is "approve" or "reject", expiry is 1-12 digits, signature is 64 hex chars
   - Reconstruct payload from first three parts, compute expected signature with `sign()`
   - Compare signatures using `hmac.compare_digest()` (never `==`)
   - If signature invalid: return `("invalid", "", "")`
   - Check expiry: if `now >= int(expiry)`, return `("expired", claim_id, decision)`
   - Otherwise return `("ok", claim_id, decision)`

4. **`record_decision(conn, claim_id, new_status)`** — Execute one UPDATE statement:
   ```sql
   UPDATE claims SET status = ?, decided_by = 'manager' 
   WHERE claim_id = ? AND status = 'manager_review'
   ```
   Get the cursor's rowcount. Return `True` if rowcount is 1, `False` if 0. Do not commit.

## Tests to Run

1. **`uv run pytest tests/test_module5.py`** — The eleven locked tests for this module
2. **`uv run pytest`** — All tests including earlier modules to check for regressions
3. **`uv run approvals.py list`** — Show waiting claims with their Approve and Reject links (file RC-10 as E013 if the list is empty)
4. **`uv run approvals.py decide "<approve_link>"`** — First call prints "Decision recorded: approved", second call prints "Decision already recorded"
5. **`uv run check.py`** — Code quality checks

## What Will Not Be Done

- No changes to any other files (`approvals.py`, `approval_pages.py`, `tests/test_module5.py` are locked)
- No new test files (the locked tests are sufficient)
- No database schema changes (the claims table already has the status column)
- No changes to how the secret key is generated or stored (handled by `approvals.py`)
- No web page changes (the manager pages are already built in `approval_pages.py`)

## Order of Work

1. Import `hmac` and `hashlib` at the top of `links.py`
2. Implement `sign()` first (needed by `make_token()` and `check_token()`)
3. Implement `make_token()` (straightforward assembly)
4. Implement `check_token()` (most complex: parsing, validation, comparison)
5. Implement `record_decision()` (database operation)
6. Run all tests and verify success criteria
