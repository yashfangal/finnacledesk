# Execution Plan - Module 1: The Gemini Call

## Files to Change

### 1. `gemini_client.py` (modify)
**What changes:** Fill the body of `call_gemini(message_text, system_instruction)` function.

**Why:** This is the only missing piece. Everything else (imports, decorator, error class, handler integration) already works.

**What stays unchanged:**
- All imports at the top
- `MODEL_NAME = "gemini-3.5-flash-lite"`
- `GeminiAPIError` class definition
- The `@traceable` decorator line above the function
- The function signature and docstring

**What gets added:**
- Apply `@retry` decorator from tenacity with `stop_after_attempt(3)` and `wait_exponential(multiplier=1, min=1, max=4)`
- Measure start time using `time.time()`
- Create Gemini client: `genai.Client(api_key=os.getenv("GEMINI_API_KEY"))`
- Call API: `client.models.generate_content(model=MODEL_NAME, contents=message_text, config=types.GenerateContentConfig(system_instruction=system_instruction))`
- Extract response text (using `getattr(response, "text", "")` to handle missing text safely)
- Read token counts from `response.usage_metadata` and map to dict keys
- Calculate duration as `time.time() - start_time`
- Return dict with `reply`, `usage_metadata`, and `duration`
- If all retries fail, tenacity raises the last exception, which we catch and convert to `GeminiAPIError`

## Tests to Run

### Unit tests (using fake Gemini)
```bash
uv run pytest tests/test_module1.py
```
Expected: All tests pass except the `@pytest.mark.live` test (which is skipped by default).

**What each test verifies:**
- `test_it_returns_the_answer()` - Basic response handling
- `test_it_returns_the_real_token_counts()` - Token count mapping from usage_metadata
- `test_it_sends_the_question_and_the_instruction()` - API call parameters
- `test_it_reports_how_long_the_call_took()` - Duration is a valid number
- `test_a_failure_is_retried()` - Single failure triggers retry
- `test_it_gives_up_after_three_attempts()` - Stops after 3 attempts
- `test_live_gemini_answers()` - Skipped unless RUN_LIVE=1

### Integration test (real Gemini call)
```bash
uv run ask.py "What is FinnacleDesk?" --as E012
```
Expected: JSON output with a reply string and usage object showing real token counts (input_tokens, output_tokens, total_tokens all > 0).

### System verification
```bash
uv run check.py
```
Expected: All 7 checks pass, including the live Gemini API check.

## What We Will NOT Do

**No changes to existing files:**
- `handler.py` - Already handles `GeminiAPIError` correctly
- `main.py` - Server routes already work
- `ask.py` - CLI tool already calls handler correctly
- `check.py` - Verification script is complete
- `ui/` - Chat page UI is complete
- `tests/test_module1.py` - Test file is locked

**No new features:**
- No conversation history (that's Module 3)
- No image support (Module 2)
- No streaming responses
- No caching or rate limiting
- No custom timeout configuration

**No library version changes:**
- Keep all versions in `pyproject.toml` as specified
- The given versions are: `pytest==9.2.0` for dev, others unpinned but working

**No environment changes:**
- `.env` file stays as-is
- No new environment variables needed

## Work Estimate
This is one small unit of work: implementing a single function body. The complexity is in correctly wiring the retry decorator, duration measurement, and token count mapping—all straightforward once the structure is clear.

**Estimated implementation time:** 10-15 minutes
**Testing and verification:** 5 minutes

## Success Criteria
1. All unit tests in `tests/test_module1.py` pass (live test skipped)
2. `uv run ask.py "What is FinnacleDesk?" --as E012` returns a reply with real token counts > 0
3. `uv run check.py` shows all PASS lines
4. No API keys appear in staged files (verified with the key-check command)
