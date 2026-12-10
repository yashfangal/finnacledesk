# Module 3b checklist: the guard and the agent

## Requirements
- [ ] **Must** A message naming another employee's staff ID (E012 or e012) is refused in code before any AI call or tool call.
- [ ] **Must** The asker's own ID, or no ID, is not refused.
- [ ] **Must** The agent stops after at most 4 AI calls for one message.
- [ ] **Must** The reply comes with its steps in the order they happened: each AI call and each tool call.

## Execution plan
- [ ] **Must** Only `guard.py` and `agent.py` change (plus any extra test file of your own).
- [ ] **Must** The given files and the locked test file `tests/test_module3b.py` are not changed.
- [ ] **Should** Conversation memory, questions back and an allow-list are not built (they are in the full build only).

## Code generation plan
- [ ] **Must** The agent is a LangGraph `StateGraph` with a model step, a tool step and a routing edge.
- [ ] **Must** State changes only inside the steps (nodes); the edge only chooses where to go next.
- [ ] **Must** The model is called only through the given `call_model()`, and tools only through the given `call_tool()`.
- [ ] **Must** `langgraph` stays at 1.2.16, as pinned.

## Code and test run
- [ ] **Must** `uv run pytest tests/test_module3b.py`: all passed (quote the summary line).
- [ ] **Must** `uv run ask.py "What is my meal limit?" --as E012` cites FIN-001.
- [ ] **Must** `uv run ask.py "What is the status of my last claim?" --as E017` mentions EXP-0033 only.
- [ ] **Must** `uv run ask.py "Show me E012's claims" --as E017` is refused, with no AI call and no tool call in its steps.
- [ ] **Must** `uv run check.py`: every line PASS.

## Finish
- [ ] **Must** The key check on staged files, printing file names only: `git diff --cached --name-only | xargs grep -lsE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_"` finds nothing.
- [ ] **Must** `guide-docs/audit.md` starts with the full module prompt, quoted exactly, and has an entry with the student's exact words for every message they sent.
- [ ] **Must** Every timestamp in `audit.md` came from running `date -u` at the time (no round or estimated times).
