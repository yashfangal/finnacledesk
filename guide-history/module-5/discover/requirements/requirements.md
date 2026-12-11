# Requirements: Module 5 — Signed Approval Links

## Goal

Implement four functions in `links.py` that create and validate signed approval links for the manager, ensuring links cannot be forged and that only the first decision on each claim is recorded, even if multiple clicks arrive simultaneously.

## Functional Requirements

### FR-1: Create HMAC-SHA256 signatures
`sign(payload, key)` creates the signature: HMAC-SHA256 of the payload (encoded as UTF-8) with the secret key, returned as 64 lowercase hexadecimal characters.

**Test:** `test_the_signature_is_hmac_sha256_in_hex()` verifies the exact hex output for a known payload and key, checks that different payloads or keys produce different signatures, and confirms all characters are hex digits.

### FR-2: Build signed tokens
`make_token(claim_id, decision, expires_at, key)` assembles a token in the format `claim_id.decision.expires_at.signature`, where the signature is `sign()` of the first three parts joined by dots.

**Test:** `test_a_good_link_works()` verifies the token has four dot-separated parts starting with the claim_id and decision.

### FR-3: Validate token form and signature
`check_token(token, key, now)` returns `("invalid", "", "")` if the token has the wrong form (not four parts, claim_id doesn't match EXP-{digits}, decision isn't "approve" or "reject", expiry isn't digits, signature isn't 64 hex characters) or if the signature doesn't match. Use `hmac.compare_digest()` for constant-time comparison.

**Test:** `test_a_changed_letter_is_refused()` changes one character in each part and expects "invalid". `test_a_link_signed_with_another_key_is_refused()` and `test_a_badly_formed_token_is_refused()` check wrong keys and malformed tokens.

### FR-4: Check token expiry
If the token's form and signature are valid, `check_token()` returns `("expired", claim_id, decision)` if `now >= expires_at`, or `("ok", claim_id, decision)` if still valid.

**Test:** `test_an_expired_link_is_refused()` checks that a token with `expires_at = NOW - 1` or `expires_at = NOW` both return "expired" when checked at NOW.

### FR-5: Record the first decision only
`record_decision(conn, claim_id, new_status)` executes one UPDATE that sets `status = new_status` and `decided_by = 'manager'` WHERE `claim_id` matches AND `status = 'manager_review'`. Returns `True` if rowcount is 1 (first click), `False` if 0 (already decided or not waiting). Does not commit.

**Test:** `test_the_first_click_records_the_decision()` verifies the first call returns True and updates the row. `test_a_second_click_changes_nothing()` confirms the second call returns False and leaves the status unchanged. `test_a_claim_that_is_not_waiting_is_never_changed()` checks that claims with other statuses are not modified.

## Guardrails

**G-1: Constant-time signature comparison**  
Signature validation uses `hmac.compare_digest()`, never `==`. String equality (`==`) stops at the first mismatched character, so timing measurements can reveal how many characters matched. `compare_digest()` takes constant time regardless of where differences occur, preventing attackers from reconstructing signatures through timing analysis.  
**Enforcement:** Code review and the checklist verify `compare_digest()` is used. Test attempts with wrong signatures must not leak timing information about partial matches.

**G-2: Security-first validation order**  
`check_token()` checks form and signature before expiry. If a token is both forged and expired, return "invalid", not "expired". This prevents attackers from learning whether a forged token's expiry timestamp was correct by observing the error type.  
**Enforcement:** Validation sequence in code: parse form, verify signature with `compare_digest()`, then check expiry. Tests verify forged tokens return "invalid" regardless of expiry state.

**G-3: Atomic "first click wins"**  
One guarded UPDATE decides whether this click was first: `UPDATE claims SET status = ?, decided_by = ? WHERE claim_id = ? AND status = 'manager_review'`. The rowcount (1 or 0) is the answer. Never read the status and then write: two simultaneous clicks could both pass the read.  
**Enforcement:** Single UPDATE statement with status check in WHERE clause. `record_decision()` does not commit; `approvals.py` owns the transaction. Tests verify second clicks change nothing.

**G-4: Strict token format validation**  
Tokens must match the exact form: claim_id (EXP- followed by digits), decision ("approve" or "reject"), expiry (1-12 decimal digits), signature (exactly 64 lowercase hex characters). Any deviation returns "invalid". Empty or malformed tokens are refused immediately.  
**Enforcement:** Parse each part and validate its pattern before signature verification. Tests check empty strings, wrong forms, and bad values.

**G-5: No side effects in pure cryptography**  
`sign()`, `make_token()`, and `check_token()` are pure functions with no database access, no file I/O, no logging of sensitive data. `record_decision()` modifies the database but does not commit, leaving transaction control to the caller.  
**Enforcement:** Function signatures accept all inputs as parameters. The secret key never appears in logs or error messages. Tests call functions directly without database setup (except `record_decision()`).

## How Requirements Will Be Tested

1. **Unit tests in `tests/test_module5.py`:** Eleven locked tests cover signature generation, token assembly, form validation, signature verification, expiry checking, first-click logic, and second-click rejection.

2. **Integration test via `approvals.py`:** Terminal command `uv run approvals.py list` shows waiting claims with Approve and Reject links. `uv run approvals.py decide "<link>"` records the decision on the first call and refuses the second.

3. **Full test suite:** `uv run pytest` passes all tests including earlier modules, confirming no regressions.

4. **Code quality:** `uv run check.py` validates formatting, type hints, and style.
