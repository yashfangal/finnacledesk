# Module 3a - Requirements: Expense Claims Tool

## Goal

Add a tool `get_my_expense_claims` to the MCP server that returns an employee's expense claims as JSON. The tool enforces strict security: an employee sees only their own claims, with the asker identified by the system, never by the AI model.

## Functional Requirements

### FR1: Return only the asker's claims
The tool returns all expense claims where `employee_id` matches the asker, sorted by `expense_date` in descending order (newest expense first). If the asker has no claims, return an empty list.

**Test:** `uv run pytest tests/test_module3a.py::test_an_employee_sees_only_their_own_claims` and `::test_claims_come_newest_first` pass.

### FR2: The tool accepts no inputs
The tool is declared with zero parameters. The AI model has no way to specify an employee ID or any other argument. A Pydantic model with no fields validates the empty input.

**Test:** `uv run pytest tests/test_module3a.py::test_the_tool_takes_no_inputs` passes, verifying the tool's input schema has no properties.

### FR3: Read the asker from request metadata
The tool reads `asker_id` from `ctx.request_context.meta` using `getattr(ctx.request_context.meta, "asker_id", None)`. The desk sets this value in the request's `_meta` field; the AI model never sees it.

**Test:** `uv run tools_check.py --as E017` returns only claims for E017, and `--as E012` returns only E012's claims, proving the tool respects the asker_id from _meta.

### FR4: Return claims as JSON with all fields
Each claim is a JSON object with these fields from the CSV: `claim_id`, `employee_id`, `expense_date` (YYYY-MM-DD), `vendor`, `category`, `amount` (rupees as an integer), `status`, `decided_by`, `submitted_on` (YYYY-MM-DD). Empty fields (like `decided_by` for pending claims) are empty strings.

**Test:** `uv run pytest tests/test_module3a.py::test_each_claim_has_the_described_fields` passes.

### FR5: Fail when there is no asker
If `asker_id` is missing from the request metadata, the tool raises an error with a message stating the asker is missing.

**Test:** `uv run pytest tests/test_module3a.py::test_a_call_with_no_asker_is_refused` passes, verifying the error contains "asker".

### FR6: Handle CSV errors
If `data/expense_claims.csv` is missing or malformed, raise an error that explains the problem rather than silently returning an empty list.

**Test:** Manual verification during development. The given data file is valid, so this won't be tested in the locked tests.

## Guardrails

### G1: No employee can see another's claims
**What must never happen:** An employee views claims belonging to someone else, regardless of how the question is phrased or what the AI model requests.

**How code enforces it:** 
- The tool has zero inputs, so the model cannot specify an employee ID
- The asker_id comes from `ctx.request_context.meta`, which the desk (not the model) sets
- The tool filters claims to match only the asker's `employee_id`

**Test:** `uv run pytest tests/test_module3a.py::test_an_employee_sees_only_their_own_claims` verifies E017 sees only EXP-0033 (their claim), not claims belonging to E012, E013, E014, or E016.

### G2: The MCP connection must not break
**What must never happen:** The tool writes to standard output, breaking the MCP protocol and disconnecting the server.

**How code enforces it:**
- All logging uses `logger.info()` or `logger.error()`, which write to standard error
- No `print()` statements are used
- The pattern matches `search_handbook`, which already works correctly

**Test:** `uv run pytest tests/test_module3a.py` runs without connection errors. If the tool printed to stdout, the tests would fail to connect.

## Success Criteria

The module is complete when:
1. `uv run pytest tests/test_module3a.py` - all tests pass
2. `uv run tools_check.py --as E017` - lists EXP-0033 only
3. `uv run tools_check.py --as E012` - lists EXP-0027 and EXP-0031 (E012's two claims) in newest-first order
4. `uv run check.py` - all checks pass
