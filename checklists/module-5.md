# Module 5 checklist: signed links and "first click wins"

## Requirements
- [ ] **Must** A token is claim_id.decision.expiry.signature, and the signature is HMAC-SHA256 (64 hex characters) over the first three parts, made with the secret key.
- [ ] **Must** A token with any changed character, the wrong form, or another key is invalid; a token at or after its expiry is expired.
- [ ] **Must** The manager's decision is recorded only if the claim is still waiting; a second click changes nothing.

## Execution plan
- [ ] **Must** Only `links.py` changes (plus any extra test file of your own).
- [ ] **Must** The given files and the locked test file `tests/test_module5.py` are not changed.

## Code generation plan
- [ ] **Must** Signatures are compared with `hmac.compare_digest`, never with `==`.
- [ ] **Must** "First click wins" is one guarded UPDATE (`... WHERE claim_id = ? AND status = 'manager_review'`) whose row count decides; no separate read-then-write.
- [ ] **Must** record_decision doesn't commit; approvals.py owns the transaction.

## Code and test run
- [ ] **Must** `uv run pytest tests/test_module5.py`: all passed (quote the summary line).
- [ ] **Must** `uv run pytest`: every earlier test still passes.
- [ ] **Must** `uv run approvals.py list` shows a waiting claim with its Approve and Reject links (file RC-10 as E013 first, if none is waiting).
- [ ] **Must** `uv run approvals.py decide "<approve link>"` prints "Decision recorded: approved", and the same command again prints "Decision already recorded".
- [ ] **Must** `uv run check.py`: every line PASS.

## Finish
- [ ] **Must** The key check on staged files, printing file names only: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds nothing.
- [ ] **Must** `data/approval.key` is never staged (`git check-ignore data/approval.key` prints it).
- [ ] **Must** `guide-docs/audit.md` starts with the full module prompt, quoted exactly, and has an entry with the student's exact words for every message they sent.
- [ ] **Must** Every timestamp in `audit.md` came from running `date -u` at the time (no round or estimated times).
