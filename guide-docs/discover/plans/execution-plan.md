# Module 3a - Execution Plan

## Files to Change

### 1. `finnacle_mcp_server/server.py`
**What:** Add the `get_my_expense_claims` tool after the existing `search_handbook` tool.

**Changes:**
- Add a Pydantic model `GetMyExpenseClaimsInput` with no fields (empty model to enforce zero inputs)
- Add the `@mcp.tool()` decorated function `get_my_expense_claims` with:
  - A `ctx: Context` parameter to access request metadata
  - Code to read `asker_id` from `getattr(ctx.request_context.meta, "asker_id", None)`
  - Error handling if `asker_id` is None
  - CSV reading logic to load `data/expense_claims.csv`
  - Filtering logic to select only claims where `employee_id == asker_id`
  - Sorting by `expense_date` in descending order (newest first)
  - Return JSON string using `json.dumps()`
- Add a comprehensive docstring for the AI model describing:
  - What the tool returns
  - Each field and its format (dates as YYYY-MM-DD, amounts in rupees)
  - That it takes no input

**Why only this file:** The given files (`mcp_runtime.py`, `tests/test_module3a.py`, data files) already work and are locked. The tool is an addition to the existing MCP server.

## Tests to Run

### During development:
1. `uv run pytest tests/test_module3a.py` - Run the locked test suite (7 tests)
2. `uv run tools_check.py --as E017` - Verify E017 sees only EXP-0033
3. `uv run tools_check.py --as E012` - Verify E012 sees EXP-0027 and EXP-0031 in correct order
4. `uv run check.py` - Verify all system checks pass

### After completion:
All four commands above must pass with no errors.

## What We Will Not Do

- **Not changing** `mcp_runtime.py` - Already correctly passes `asker_id` in `_meta`
- **Not changing** `tests/test_module3a.py` - Locked test file
- **Not changing** data files - Synthetic data is given
- **Not adding** pagination - Small dataset, return all matching claims
- **Not adding** status filtering - Return all claims regardless of status
- **Not adding** caching - Read CSV fresh each time for simplicity
- **Not validating** employee existence in `employees.csv` - Return empty list for unknown employees
- **Not adding** the agent that calls this tool - That's Module 3b

## Work Units

This module has **one unit of work:**

1. Add the `get_my_expense_claims` tool to `finnacle_mcp_server/server.py` following the pattern of `search_handbook`, with strict security enforcement (zero inputs, asker from _meta only), and verify with all four test commands.
