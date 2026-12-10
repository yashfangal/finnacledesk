# G.U.I.D.E. Audit Trail - Module 3a

## Start, 2026-12-10T11:01:59Z
**Student said:** "<session_context>
Only the last <session_context> block is current; it remains current until a later block supersedes it.
The current model is Claude Sonnet 4.5.
</session_context>

<role>

Act as a careful Python engineer pairing with me. I am a student learning how AI agents use tools, so explain your choices in plain words as you go.

</role>

<context>

FinnacleDesk is a Finance help desk that runs on my laptop. Its chat page sends every message to `handle(message, asker)` in `handler.py`. Modules 1 and 2 already work: the desk answers Finance rule questions from the handbook and cites the rule ID.

In this module the desk gets its first tool for private data: an employee's own expense claims. A bank or a finance team cares about one thing above all here: an employee must never see someone else's claims, however the question is worded. That is why the tool must learn who is asking from the system, never from the AI model, which only writes the tool's arguments.

This is part 3a. Part 3b, later, builds the agent that decides when to call this tool. Until then the chat page can't use this tool, so check it with the commands in the success criteria, not in the chat page.

</context>

<given>

These files are given and already work. Read them before you plan, and use them as they are:

- `finnacle_mcp_server/server.py`: an MCP server built with FastMCP. Its `search_handbook` tool is the pattern to follow: how a tool is declared, how its description is written, and how it reads who is asking.

- `mcp_runtime.py`: opens a fresh connection to the MCP server for each message and passes who is asking in the request's `_meta`. You don't need to change it.

- `tests/test_module3a.py`: the tests your work must pass. They are locked: don't change them. If you want an extra test, add it in a new file.

- `data/expense_claims.csv` and `data/employees.csv`: synthetic claims and staff.

</given>

<task>

Add one tool to `finnacle_mcp_server/server.py`: `get_my_expense_claims`. It returns the claims of the employee who is asking, newest first, as JSON.

</task>

<rules>

- Read the asker inside the tool with `getattr(ctx.request_context.meta, "asker_id", None)`. The meta is an object, not a dictionary. If there is no asker, raise an error that says so.

- Give the tool no inputs at all, so the model has no way to name an employee. Check that with a Pydantic model that accepts no fields.

- Write the tool's description for the AI model: what it returns, each field and its format (dates as YYYY-MM-DD, amounts in rupees), and that it takes no input.

- Log to standard error only. The MCP server talks to the desk over standard output, so a single print breaks the connection.

- Use the library versions already pinned in `pyproject.toml`: `mcp` 1.30.0. If you think a version is wrong, check PyPI rather than your memory, because these versions are newer than most training data.

</rules>

<success_criteria>

The module is done when all of these are true, each shown with real output you have just printed:

1. `uv run pytest tests/test_module3a.py` passes.

2. `uv run tools_check.py --as E017` lists EXP-0033 and no claim of any other employee.

3. `uv run tools_check.py --as E012` lists only E012's claims.

4. `uv run check.py` passes every line.

</success_criteria>

<how_we_work>

Follow the classroom G.U.I.D.E. workflow in `.kiro/steering/`. Before you write the requirements, ask me your questions in the questions file, and list any assumptions you are making. This module has one deliverable, the tool; suggest anything more at the end in one line instead of building it.

</how_we_work>"
**Done:** Read guide state (created for new module), read existing code (server.py, test_module3a.py, mcp_runtime.py), examined data files and check scripts.
**Decision:** Starting Module 3a requirements phase. Will prepare verification questions next.

## Requirements, 2026-12-10T11:31:28Z
**Student said:** "I've answered all the questions. Please continue."
**Done:** Wrote requirements.md with six functional requirements, two guardrails, and test criteria. Verified against checklist.
**Decision:** Requirements approved (all checklist items PASS).

## Execution plan, 2026-12-10T11:33:25Z
**Student said:** "yes, proceed"
**Done:** Wrote execution-plan.md specifying changes to server.py only, tests to run, and what we will not do.
**Decision:** Execution plan ready for approval.

## Code generation plan, 2026-12-10T11:34:55Z
**Student said:** "proceed"
**Done:** Wrote code-generation-plan.md with 7 steps: add input model, function skeleton, read asker, parse CSV, filter/sort, return JSON, run tests.
**Decision:** Code generation plan ready for approval.

## Code generation plan approval, 2026-12-10T11:40:09Z
**Student said:** "yes proceed"
**Done:** Code generation plan approved. Starting implementation.
**Decision:** Writing the get_my_expense_claims tool now.

## Code and test run complete, 2026-12-10T11:43:32Z
**Student said:** "Please make sure guide-docs/guide-state.md and audit.md are up to date. Then run git add -A and check the staged files for keys with this one command, which prints file names only: git grep --cached -lE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_". Never open or search .env. If the command lists no files, show me the staged files, then commit with the message "Module 3a: the claims tool"."
**Done:** Implemented get_my_expense_claims tool in server.py. All tests pass: pytest (7 passed), tools_check for E017 (EXP-0033 only), tools_check for E012 (EXP-0031, EXP-0027), check.py (8/8 passed).
**Decision:** Proceeding to Finish stage: update state files, stage changes, check for keys, commit.

## Finish, 2026-12-10T11:43:32Z
**Summary:** Module 3a complete. Added `get_my_expense_claims` tool to finnacle_mcp_server/server.py with strict security: zero inputs, asker from _meta only, returns only the calling employee's claims sorted by expense_date newest first.

**What was built:**
- Empty Pydantic input model `GetMyExpenseClaimsInput` to enforce zero parameters
- Tool function with comprehensive docstring describing all 9 JSON fields (dates as YYYY-MM-DD, amounts as integer rupees)
- Asker validation using `getattr(ctx.request_context.meta, "asker_id", None)`
- CSV reading with error handling for missing/malformed files
- Filtering by employee_id and sorting by expense_date descending
- Logging to stderr only (never stdout to preserve MCP protocol)

**Tests passed:**
- `uv run pytest tests/test_module3a.py`: 7 passed in 16.07s
- `uv run tools_check.py --as E017`: Returns only EXP-0033 (E017's claim)
- `uv run tools_check.py --as E012`: Returns EXP-0031 and EXP-0027 (E012's claims, newest first)
- `uv run check.py`: 8/8 checks passed

**Security guardrails verified:**
- No employee can see another's claims (tool has zero inputs, asker from _meta only)
- MCP connection stable (logging to stderr only, all tests connect successfully)

**Files changed:**
- `finnacle_mcp_server/server.py`: Added imports (csv, Path), GetMyExpenseClaimsInput model, get_my_expense_claims tool function

**Suggestion for future enhancement:** Consider adding a date range filter or status filter as optional parameters in a future version if employees need to query specific subsets of their claims.
