# Module 3a - Code Generation Plan

## Steps

### Step 1: Add the empty input model
- [x] Add `GetMyExpenseClaimsInput` as an empty Pydantic `BaseModel` class (no fields)
- [x] Place it after `SearchHandbookInput` in `server.py`
- [x] This enforces that the tool accepts zero arguments

### Step 2: Add the tool function skeleton
- [x] Add the `@mcp.tool()` decorator
- [x] Define function `get_my_expense_claims(ctx: Context) -> str`
- [x] Add comprehensive docstring for the AI model that describes:
  - [x] What the tool returns (expense claims for the calling employee)
  - [x] That it takes no input
  - [x] Each field in the returned JSON and its format:
    - [x] `claim_id`: string claim identifier
    - [x] `employee_id`: string employee identifier
    - [x] `expense_date`: date as YYYY-MM-DD
    - [x] `vendor`: string vendor name
    - [x] `category`: string expense category
    - [x] `amount`: integer rupees (no decimals)
    - [x] `status`: string status (e.g., "approved", "pending")
    - [x] `decided_by`: string (empty for pending claims)
    - [x] `submitted_on`: date as YYYY-MM-DD
  - [x] That results are sorted newest first by expense_date

### Step 3: Read and validate the asker
- [x] Use `asker_id = getattr(ctx.request_context.meta, "asker_id", None)` to read who is asking
- [x] Add logging: `logger.info("get_my_expense_claims called by %s", asker_id)`
- [x] If `asker_id is None`, raise a `ValueError` with message "Missing asker_id in request metadata"

### Step 4: Read and parse the CSV
- [x] Import `csv` module at the top of the file
- [x] Use `Path(__file__).parent.parent / "data" / "expense_claims.csv"` to get the CSV path
- [x] Open the file and use `csv.DictReader` to parse it
- [x] Wrap in try/except to catch `FileNotFoundError` and `csv.Error`, raising a clear error message

### Step 5: Filter and sort the claims
- [x] Filter rows where `row["employee_id"] == asker_id`
- [x] Collect matching rows as a list of dictionaries
- [x] Convert `amount` field from string to integer for each claim
- [x] Sort by `expense_date` in descending order (newest first)

### Step 6: Return JSON
- [x] Use `json.dumps(claims, ensure_ascii=False)` to convert the list to JSON
- [x] Return the JSON string

### Step 7: Run all tests
- [x] Run `uv run pytest tests/test_module3a.py` and verify all 7 tests pass
- [x] Run `uv run tools_check.py --as E017` and verify only EXP-0033 is returned
- [x] Run `uv run tools_check.py --as E012` and verify EXP-0031 and EXP-0027 (in that order)
- [x] Run `uv run check.py` and verify all checks pass
- [x] Quote the real output from each command

## Technical Notes

**Why getattr() instead of dictionary access:** The `ctx.request_context.meta` is a Pydantic object, not a dict, so we use `getattr()` with a default of `None`.

**Why no Annotated parameter:** Unlike `search_handbook` which has a `question` parameter, this tool has zero parameters. Only `ctx: Context` is in the signature.

**Why sort by expense_date not submitted_on:** The requirement specifies sorting by the expense date itself (when the expense occurred), not when the claim was submitted.

**Why read CSV every time:** No caching is needed. The CSV is small and this keeps the code simple and stateless.

**Why logger not print:** The MCP server communicates over stdout, so any print() would break the protocol. All logging goes to stderr via the logger.
