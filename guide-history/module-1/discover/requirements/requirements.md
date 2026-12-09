# Requirements - Module 1: The Gemini Call

## Goal
Implement `call_gemini(message_text, system_instruction)` to send a question to Google's Gemini API and return the answer with accurate token usage counts. The function must retry transient failures and report real costs so FinnacleDesk can answer reliably and track expenses.

## Functional Requirements

### FR1: Call Gemini API
- Create a Gemini client using `genai.Client(api_key=os.getenv("GEMINI_API_KEY"))`
- Call `client.models.generate_content()` with:
  - `model=MODEL_NAME` (the given constant "gemini-3.5-flash-lite")
  - `contents=message_text` (the user's question)
  - `config=types.GenerateContentConfig(system_instruction=system_instruction)` (desk's personality)
- Extract the answer text from the response
- Return empty string `""` if the response has no text

**Test:** `test_it_returns_the_answer()` and `test_it_sends_the_question_and_the_instruction()` verify the call structure and response handling.

### FR2: Return accurate token counts
- Read token counts from the response's `usage_metadata` attributes:
  - `prompt_token_count` → `input_tokens`
  - `candidates_token_count` → `output_tokens`
  - `total_token_count` → `total_tokens`
- Never estimate, calculate, or invent token counts—only report what Gemini provides
- LangSmith reads these counts from the returned dict to calculate cost

**Test:** `test_it_returns_the_real_token_counts()` verifies the counts come from the API response with the correct field mapping.

### FR3: Measure call duration
- Capture wall-clock time from function entry to exit (including retry waits)
- Return duration in seconds as a float
- This shows employees how long they waited for an answer

**Test:** `test_it_reports_how_long_the_call_took()` verifies duration is a non-negative number.

### FR4: Retry transient failures
- Use tenacity's `@retry` decorator with:
  - `stop_after_attempt(3)` - maximum 3 attempts total
  - `wait_exponential(multiplier=1, min=1, max=4)` - wait 1s, then 2s, then 4s
- Apply decorator to the entire function (includes client creation)
- If all 3 attempts fail, raise `GeminiAPIError("Gemini API unavailable after 3 attempts")`
- The handler catches this and shows a friendly message to the employee

**Test:** `test_a_failure_is_retried()` verifies one failure triggers a second attempt. `test_it_gives_up_after_three_attempts()` verifies we stop at 3 attempts and raise the error.

### FR5: Return structured result
Return a dict with three keys:
- `reply`: string (the answer text, or "" if none)
- `usage_metadata`: dict with `input_tokens`, `output_tokens`, `total_tokens` (all integers)
- `duration`: float (seconds including retries)

**Test:** All tests verify this structure is returned correctly.

## Guardrails

### G1: Protect the API key
- Read key from environment only: `os.getenv("GEMINI_API_KEY")`
- Never print, log, or write the key to any file
- The key stays in `.env` which is already gitignored

**Enforcement:** Code review before commit. The finish checklist includes a key-scanning command that must find nothing in staged files.

### G2: Use real token counts only
- Never estimate tokens from text length
- Never return hardcoded or placeholder values
- If Gemini provides zero or missing counts, return what was provided—don't invent data

**Enforcement:** The test `test_it_returns_the_real_token_counts()` explicitly checks we read from `usage_metadata`. The docstring warns against making up counts.

### G3: Preserve existing integrations
- Keep the `@traceable` decorator line unchanged (LangSmith integration)
- Keep all imports, `MODEL_NAME`, and `GeminiAPIError` as given
- Don't modify `handler.py`, `main.py`, `ask.py`, `check.py`, `ui/`, or the test file

**Enforcement:** The execution plan checklist explicitly lists which files must not change. Code review verifies the `@traceable` line stays intact.

## Testing Approach

**Unit tests** (`tests/test_module1.py`):
- Use a fake Gemini client that simulates responses and failures
- No API key needed for these tests
- Test all success and failure paths in isolation
- Run with: `uv run pytest tests/test_module1.py`

**Integration test** (`uv run ask.py`):
- Calls the real Gemini API with a real key
- Verifies end-to-end flow through handler and client
- Checks that real token counts appear in the output

**System check** (`uv run check.py`):
- Verifies all endpoints and integrations work
- Includes a live Gemini call test
- Confirms LangSmith tracing is configured

**Live API test** (marked `@pytest.mark.live`):
- Only runs when `RUN_LIVE=1` is set
- Calls real Gemini to verify production behavior
- Skipped by default to avoid unnecessary API usage

Success means all unit tests pass, `ask.py` returns a reply with token counts, and `check.py` shows all PASS.
