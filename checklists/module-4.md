# Module 4 checklist: deciding a claim in code

## Requirements
- [ ] **Must** decide_claim uses three rules, in order: FIN-001 meal limit by grade, FIN-003 deadline (30 days passes, 31 fails), FIN-008 duplicate.
- [ ] **Must** A duplicate is refused (FIN-008), a late claim is refused (FIN-003), and a claim passing all three is approved (AUTO-001).
- [ ] **Must** Anything not clearly fine (over the limit, no limit known for the grade) goes to manager review, never to approval.
- [ ] **Must** The decision is made in code: no AI call, no files, no database inside decide_claim.

## Execution plan
- [ ] **Must** Only `claim_rules.py` changes (plus any extra test file of your own).
- [ ] **Must** The given files and the locked test file `tests/test_module4.py` are not changed.

## Code generation plan
- [ ] **Must** Duplicates are found with a set (or dict) of (vendor, date) pairs built once from earlier_claims, with vendors compared ignoring capitals and extra spaces.
- [ ] **Must** Dates are compared as dates (datetime.date), not as text.
- [ ] **Must** Each check records rule_id, name, what was compared, and passed.

## Code and test run
- [ ] **Must** `uv run pytest tests/test_module4.py`: all passed (quote the summary line).
- [ ] **Must** `uv run pytest`: every earlier test still passes.
- [ ] **Must** `uv run ask.py --receipt receipts/RC-14.png --as E012` then `uv run ask.py "Yes, file it" --as E012`: approved (AUTO-001). (RC-14, not RC-01: RC-01 is kept for the student's done checks.)
- [ ] **Must** `uv run check.py`: every line PASS.

## Finish
- [ ] **Must** The key check on staged files, printing file names only: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds nothing.
- [ ] **Must** `guide-docs/audit.md` starts with the full module prompt, quoted exactly, and has an entry with the student's exact words for every message they sent.
- [ ] **Must** Every timestamp in `audit.md` came from running `date -u` at the time (no round or estimated times).
