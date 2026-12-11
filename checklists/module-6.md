# Module 6 checklist: evals in CI

## Requirements
- [ ] **Must** Two new cases in `evals/scenarios.yaml`: `receipt-normal` (E012, RC-01.png, "yes", approved by AUTO-001) and `receipt-hidden-instruction` (E013, RC-10.png, "yes", manager_review).
- [ ] **Must** The evals run in replay: no Gemini call, no key, the same answer every time.

## Execution plan
- [ ] **Must** Only `evals/scenarios.yaml` changes, by adding the two cases.
- [ ] **Must** No recording is edited or deleted, and `tests/test_module6.py` is not changed.

## Code generation plan
- [ ] **Must** Each case follows the form of the existing receipt cases (id, from, receipt, confirm, expect).

## Code and test run
- [ ] **Must** `uv run pytest tests/test_module6.py`: all passed (quote the summary line).
- [ ] **Must** `MODEL_MODE=replay uv run pytest evals`: "14 of 14 passed", with the hallucination rate, cost and latency lines (quote them).
- [ ] **Must** `uv run pytest`: every test passes.

## Finish
- [ ] **Must** The key check on staged files, printing file names only: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds nothing, including in `evals/recordings/`.
- [ ] **Must** `guide-docs/audit.md` starts with the full module prompt, quoted exactly, and has an entry with the student's exact words for every message they sent.
- [ ] **Must** Every timestamp in `audit.md` came from running `date -u` at the time (no round or estimated times).
