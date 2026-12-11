# Code Generation Plan: Module 5

## Step 1: Add imports
- [x] Add `import hmac` at the top of `links.py`
- [x] Add `import hashlib` at the top of `links.py`
- [x] Add `import re` at the top of `links.py` (for pattern validation in check_token)

## Step 2: Implement sign()
- [x] Remove the `raise NotImplementedError` line
- [x] Encode the payload as UTF-8 bytes: `payload.encode('utf-8')`
- [x] Create HMAC object: `hmac.new(key, payload_bytes, hashlib.sha256)`
- [x] Return the hexadecimal digest: `.hexdigest()`
- [x] Verify return type is lowercase hex string (64 characters)

## Step 3: Implement make_token()
- [x] Remove the `raise NotImplementedError` line
- [x] Build the payload: `f"{claim_id}.{decision}.{expires_at}"`
- [x] Call `sign(payload, key)` to get the signature
- [x] Return the full token: `f"{payload}.{signature}"`

## Step 4: Implement check_token() - Initial validation
- [x] Remove the `raise NotImplementedError` line
- [x] Strip whitespace from token: `token = token.strip()`
- [x] Check for empty string: if not token, return `("invalid", "", "")`
- [x] Split by dots: `parts = token.split(".")`
- [x] Check part count: if `len(parts) != 4`, return `("invalid", "", "")`
- [x] Unpack parts: `claim_id, decision, expiry_str, signature = parts`

## Step 5: Implement check_token() - Format validation
- [x] Validate claim_id pattern: if not `re.match(r'^EXP-\d+$', claim_id)`, return `("invalid", "", "")`
- [x] Validate decision: if `decision not in ('approve', 'reject')`, return `("invalid", "", "")`
- [x] Validate expiry format: if not `re.match(r'^\d{1,12}$', expiry_str)`, return `("invalid", "", "")`
- [x] Validate signature format: if not `re.match(r'^[0-9a-f]{64}$', signature)`, return `("invalid", "", "")`

## Step 6: Implement check_token() - Signature verification
- [x] Reconstruct payload: `payload = f"{claim_id}.{decision}.{expiry_str}"`
- [x] Compute expected signature: `expected = sign(payload, key)`
- [x] Compare using constant-time function: `if not hmac.compare_digest(signature, expected)`, return `("invalid", "", "")`

## Step 7: Implement check_token() - Expiry check
- [x] Convert expiry string to int: `expires_at = int(expiry_str)`
- [x] Check if expired: `if now >= expires_at`, return `("expired", claim_id, decision)`
- [x] Return success: `return ("ok", claim_id, decision)`

## Step 8: Implement record_decision()
- [x] Remove the `raise NotImplementedError` line
- [x] Execute the guarded UPDATE: `cursor = conn.execute("UPDATE claims SET status = ?, decided_by = 'manager' WHERE claim_id = ? AND status = 'manager_review'", (new_status, claim_id))`
- [x] Get the row count: `rowcount = cursor.rowcount`
- [x] Return True if first click: `return rowcount == 1`

## Step 9: Run Module 5 tests
- [x] Run `uv run pytest tests/test_module5.py -v`
- [x] Verify all 11 tests pass
- [x] Fix any failures before proceeding

## Step 10: Run all tests
- [x] Run `uv run pytest`
- [x] Verify all tests pass including earlier modules
- [x] Fix any regressions

## Step 11: Integration test - list waiting claims
- [x] Run `uv run approvals.py list`
- [x] If no claims waiting, file RC-10: `uv run ask.py --receipt receipts/RC-10.png --as E013`
- [x] Then confirm: `uv run ask.py "Yes, file it" --as E013`
- [x] Run `uv run approvals.py list` again and verify Approve/Reject links appear

## Step 12: Integration test - decide with link
- [x] Copy the Approve link from the list output
- [x] Run `uv run approvals.py decide "<approve_link>"`
- [x] Verify output: "Decision recorded: approved"
- [x] Run the same command again
- [x] Verify output: "Decision already recorded"

## Step 13: Code quality check
- [x] Run `uv run check.py`
- [x] Verify all checks pass
- [x] Fix any formatting or style issues
