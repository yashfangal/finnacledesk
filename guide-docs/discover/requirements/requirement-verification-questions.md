# Requirements Verification Questions - Module 1

## Question 1: Empty response handling
When Gemini returns a response but the text field is empty or missing, what should `call_gemini()` return?

**A.** Return empty string `""` for the reply field (recommended - matches the docstring)  
**B.** Retry the call as if it failed  
**C.** Raise GeminiAPIError  
**D.** Other (please describe)

**Recommended:** A - The docstring already says `reply: the answer's text ("" if there is none)`, so we should return an empty string and let the handler decide how to present it.

[Answer]: A

---

## Question 2: Retry logic scope
Should the retry decorator wrap the entire function (including client creation) or just the API call itself?

**A.** Wrap the entire function including client creation (recommended - simpler, handles all transient errors)  
**B.** Wrap only the `generate_content()` call  
**C.** Manual retry loop with try/except  
**D.** Other (please describe)

**Recommended:** A - Wrapping the whole function is simpler and ensures we retry even if client creation fails transiently. The decorator is cleaner than manual loops.

[Answer]: A

---

## Question 3: Error message content
When all 3 retry attempts fail, what should the GeminiAPIError message contain?

**A.** Generic message like "Gemini API unavailable after 3 attempts" (recommended - safe, no internal details leaked)  
**B.** Include the actual error from Gemini  
**C.** Include both attempt count and original error  
**D.** Other (please describe)

**Recommended:** A - The handler already converts this to a user-friendly message, so we just need something clear for logging. Including raw errors might leak implementation details.

[Answer]: A

---

## Question 4: Duration measurement
Should the duration field include retry wait times?

**A.** Yes, measure total wall-clock time from function entry to exit (recommended - shows real cost)  
**B.** No, measure only the actual API call times  
**C.** Other (please describe)

**Recommended:** A - The docstring says "the seconds the call took, including any retries", so we measure the total time an employee waits for an answer.

[Answer]: A

---

## Question 5: Token count validation
If the response's `usage_metadata` is missing or has zero tokens, should we:

**A.** Return zeros and let the caller handle it (recommended - defensive, matches reality)  
**B.** Raise an error because this shouldn't happen  
**C.** Estimate tokens based on text length  
**D.** Other (please describe)

**Recommended:** A - The requirement says "never estimate or invent them", so if Gemini doesn't provide counts, we return what we got (even if zero) and trust the upstream API.

[Answer]: D - "Don't handle it specially. Read the token counts from usage_metadata, mapped as in the answer about token names."

---

## Assumptions

1. **Tenacity import is correct:** The imports already include `from tenacity import retry, stop_after_attempt, wait_exponential`, so I'll use the decorator pattern with these functions.

2. **Time measurement approach:** I'll use `time.time()` at the start and end to calculate duration, since the `time` module is already imported.

3. **API key presence:** If `GEMINI_API_KEY` is missing from the environment, `genai.Client()` will handle the error—we don't need to check explicitly before calling it.

4. **Response structure:** Based on the test file's `SimpleNamespace` mock, the real Gemini response has `.text` and `.usage_metadata` attributes with `prompt_token_count`, `candidates_token_count`, and `total_token_count`.

5. **Error types to retry:** Any exception during the call (network errors, 503 overload, etc.) should trigger a retry, so I'll catch broad exceptions and let tenacity handle the retry logic.
