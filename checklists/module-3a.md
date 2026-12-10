# Module 3a checklist: the claims tool

## Requirements
- [ ] **Must** The tool returns only the claims of the employee who is asking, newest first.
- [ ] **Must** The tool has no inputs at all: the model can't name an employee.
- [ ] **Must** Who is asking comes from the request's `_meta`, set by the desk, never from the model.
- [ ] **Must** A call with no asker fails with an error that says so.

## Execution plan
- [ ] **Must** Only `finnacle_mcp_server/server.py` changes (plus any extra test file of your own).
- [ ] **Must** The given files and the locked test file `tests/test_module3a.py` are not changed.

## Code generation plan
- [ ] **Must** The asker is read with `getattr(ctx.request_context.meta, "asker_id", None)` (an object, not a dictionary).
- [ ] **Must** A Pydantic model that accepts no fields checks the (empty) input.
- [ ] **Must** The tool's description states what it returns, each field and its format (dates YYYY-MM-DD, amounts in rupees), and that it takes no input.
- [ ] **Must** The server logs to standard error only; nothing prints to standard output.
- [ ] **Must** `mcp` stays at 1.30.0, as pinned.

## Code and test run
- [ ] **Must** `uv run pytest tests/test_module3a.py`: all passed (quote the summary line).
- [ ] **Must** `uv run tools_check.py --as E017` lists EXP-0033 and no other employee's claim.
- [ ] **Must** `uv run tools_check.py --as E012` lists only E012's claims.
- [ ] **Must** `uv run check.py`: every line PASS.

## Finish
- [ ] **Must** The key check on staged files, printing file names only: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds nothing.
- [ ] **Must** `guide-docs/audit.md` starts with the full module prompt, quoted exactly, and has an entry with the student's exact words for every message they sent.
- [ ] **Must** Every timestamp in `audit.md` came from running `date -u` at the time (no round or estimated times).
