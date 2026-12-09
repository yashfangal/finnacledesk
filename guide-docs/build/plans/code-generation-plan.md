# Code Generation Plan - Module 1: The Gemini Call

## Implementation Steps

### Step 1: Add the retry decorator
- [x] Add `@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4))` above the existing `@traceable` decorator
- [x] This decorator wraps the entire function to retry any failure (network errors, API overload, etc.)
- [x] Tenacity will automatically handle the retry logic: attempt 1 → wait 1s → attempt 2 → wait 2s → attempt 3 → give up

**Why here:** Wrapping the whole function means we retry even if client creation fails transiently. The decorator is cleaner than manual try/except loops.

### Step 2: Wrap function body in try/except for final error handling
- [x] Add `try:` block around the implementation
- [x] Add `except Exception as e:` block at the end that raises `GeminiAPIError("Gemini API unavailable after 3 attempts")`

**Why:** After tenacity exhausts all 3 attempts, it raises the last exception. We catch it and convert to our custom `GeminiAPIError` that the handler expects.

### Step 3: Capture start time
- [x] Add `start_time = time.time()` as the first line in the try block

**Why:** We need to measure total wall-clock time including retries, so we capture the timestamp at function entry.

### Step 4: Create Gemini client and make API call
- [x] Create client: `client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))`
- [x] Call API: `response = client.models.generate_content(model=MODEL_NAME, contents=message_text, config=types.GenerateContentConfig(system_instruction=system_instruction))`

**Why:** This follows the exact pattern specified in the requirements. The `GenerateContentConfig` passes the system instruction that gives the desk its personality.

### Step 5: Extract response text safely
- [x] Extract text: `reply_text = getattr(response, "text", "")`

**Why:** Using `getattr` with default `""` handles cases where the response has no text field, matching the docstring requirement: "reply: the answer's text ("" if there is none)".

### Step 6: Extract token counts from usage_metadata
- [x] Read usage_metadata: `usage = response.usage_metadata`
- [x] Create dict: `usage_dict = {"input_tokens": usage.prompt_token_count, "output_tokens": usage.candidates_token_count, "total_tokens": usage.total_token_count}`

**Why:** We map Gemini's field names to our expected names. These are the real counts from the API—never estimated or invented.

### Step 7: Calculate duration
- [x] Calculate: `duration = time.time() - start_time`

**Why:** Total time from entry to exit, including all retries and waits, shows the real cost to the employee waiting for an answer.

### Step 8: Return structured result
- [x] Return: `return {"reply": reply_text, "usage_metadata": usage_dict, "duration": duration}`

**Why:** This matches the structure the handler expects and the test suite validates.

## Verification Steps

### After implementation:

- [x] Read the modified `gemini_client.py` to verify the `@traceable` decorator line is unchanged
- [x] Run unit tests: `uv run pytest tests/test_module1.py`
- [x] Run integration test: `uv run ask.py "What is FinnacleDesk?" --as E012`
- [x] Run system check: `uv run check.py`
- [x] Verify all three produce the expected output with real token counts

## Checklist Verification

This plan satisfies the Code Generation Plan checklist items:

**"The call uses `genai.Client(...).models.generate_content(model=MODEL_NAME, contents=..., config=types.GenerateContentConfig(system_instruction=...))`"**
- Covered in Step 4: exact API call structure specified

**"The retry allows 3 attempts in all, with a growing wait"**
- Covered in Step 1: `@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=4))`

**"The given `@traceable` line above `call_gemini()` stays as it is"**
- Noted in Step 1 (decorator goes above @traceable) and verification steps (explicitly check it's unchanged)
