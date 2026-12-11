# Requirement Verification Questions: Module 5

These questions clarify design choices where the answer changes what I build. Please fill in your answer after each `[Answer]:` line.

---

## Question 1: Token validation order
When `check_token()` finds multiple problems with a token (wrong signature AND expired, or bad form AND expired), which outcome should it return?

**Options:**
- A. Check form first, then signature, then expiry: return "invalid" for form/signature problems even if the token is also expired
- B. Check expiry first: return "expired" if the expiry time has passed, even if signature or form is wrong
- C. The order doesn't matter: pick the first problem found
- D. Other (please describe)

**Recommended:** A — Check form and signature before expiry. This prevents an attacker from learning whether a forged token's expiry was valid by seeing "expired" vs "invalid".

**Reasoning:** Security-first validation means refusing forged tokens as "invalid" regardless of their expiry state, so timing analysis can't reveal whether the expiry matched.

[Answer]: 

---

## Question 2: Claim ID pattern strictness
The tests show claim IDs like "EXP-0035" and "EXP-0036". Should `check_token()` validate the claim ID format strictly?

**Options:**
- A. Yes: refuse tokens where claim_id doesn't match the pattern (letters, hyphen, digits)
- B. No: accept any non-empty string as a claim_id, let the database decide if it exists
- C. Validate that it starts with "EXP-" but allow any characters after the hyphen
- D. Other (please describe)

**Recommended:** A — The docstring says "claim IDs look like EXP-0035", and the test uses that pattern. Strict validation catches malformed tokens early.

**Reasoning:** A strict pattern (uppercase letters, hyphen, digits) matches the existing claim IDs in the system and prevents accepting garbage tokens.

[Answer]: 

---

## Question 3: Decision word strictness
The token format uses "approve" or "reject". Should `check_token()` accept only these exact strings?

**Options:**
- A. Yes: refuse tokens where decision is not exactly "approve" or "reject"
- B. Accept "approve", "reject", "approved", "rejected" as synonyms
- C. Accept any non-empty string
- D. Other (please describe)

**Recommended:** A — The docstring specifies "the decision is approve or reject", and approvals.py's DECISIONS dict maps only these two words.

**Reasoning:** Strict validation prevents tokens with typos or wrong words from passing form checks.

[Answer]: 

---

## Question 4: Expiry boundary behavior
The docstring says "a token at or after its expiry is expired". Should a token whose expiry equals the current time be treated as expired?

**Options:**
- A. Yes: expired if `now >= expires_at` (the token expires at the exact second)
- B. No: expired only if `now > expires_at` (the token is still valid at the exact expiry second)
- C. Other (please describe)

**Recommended:** A — "at or after" means `>=`. The test `test_an_expired_link_is_refused()` checks `NOW` against `NOW` and expects "expired".

**Reasoning:** The test explicitly checks this boundary: `check_token(make_token("EXP-0035", "reject", NOW, KEY), KEY, NOW)[0] == "expired"`.

[Answer]: 

---

## Question 5: Empty or whitespace-only tokens
How should `check_token()` handle an empty string or a string with only whitespace?

**Options:**
- A. Return `("invalid", "", "")` immediately without attempting to parse
- B. Try to parse it and return invalid when parsing fails
- C. Treat empty string as a special case and return a different outcome
- D. Other (please describe)

**Recommended:** A — The test `test_a_badly_formed_token_is_refused()` includes `""` and expects `("invalid", "", "")`.

**Reasoning:** An empty token clearly has invalid form. Checking early avoids parsing errors.

[Answer]: 

---

## Assumptions

Based on the given files, tests, and rules, I'm making these assumptions unless you say otherwise:

1. **HMAC encoding:** The payload for `sign()` is encoded as UTF-8 bytes before hashing, and the signature is returned as 64 lowercase hexadecimal characters.

2. **Token parts separator:** The four parts of a token are joined and split by a single dot character (`.`).

3. **Expiry format:** The expiry timestamp is an integer (seconds since Unix epoch, UTC), stored as a decimal string in the token.

4. **Signature comparison:** `hmac.compare_digest()` is used for constant-time comparison to prevent timing attacks that could reveal partial signature matches.

5. **record_decision() return value:** Returns `True` if this was the first click (rowcount = 1), `False` if the claim was already decided or not waiting (rowcount = 0).

6. **Database error handling:** `record_decision()` does not catch exceptions; if the UPDATE fails, the exception propagates to `approvals.py` which owns the transaction.

Please confirm these assumptions or correct any that need changes.

[Assumptions confirmed]: 
