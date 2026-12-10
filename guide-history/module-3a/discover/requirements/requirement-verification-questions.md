# Module 3a - Requirements Verification Questions

Before writing the requirements, I need to clarify a few design choices. Each question has options A to D and a final "Other" option.

---

## Question 1: How should the tool handle CSV parsing errors?

If the expense_claims.csv file is malformed or missing, what should the tool do?

**Options:**
- A) Raise an error that explains the problem (recommended)
- B) Return an empty list silently
- C) Log the error to stderr and return an empty list
- D) Let the Python CSV parser's exception propagate

**Recommendation:** A - Raise an error with a clear message, because a missing or corrupt data file means something is wrong with the deployment, and the desk should know immediately rather than silently returning no claims.

**[Answer]:** A

---

## Question 2: Should the tool validate that the asker_id exists in employees.csv?

The test file shows that an unknown employee (E999) gets an empty list. Should the tool check if the asker is a real employee first?

**Options:**
- A) No, return an empty list for any asker_id not in the claims data (recommended)
- B) Yes, check employees.csv and raise an error if the asker is unknown
- C) Yes, but only log a warning to stderr if the asker is unknown
- D) Other (please describe)

**Recommendation:** A - Return an empty list for unknown employees. This is simpler and matches the test's expectation. An unknown employee ID in production suggests a configuration problem, but that's outside this tool's scope.

**[Answer]:** A

---

## Question 3: What date format should be used in the returned JSON?

The CSV has dates like "2026-12-07". The tool's description should tell the model what format to expect.

**Options:**
- A) YYYY-MM-DD (ISO 8601 date, as in the CSV) (recommended)
- B) DD/MM/YYYY (common in India)
- C) Unix timestamp (seconds since epoch)
- D) Other (please describe)

**Recommendation:** A - Keep the ISO 8601 format (YYYY-MM-DD) from the CSV. It's unambiguous, sortable, and standard for JSON APIs.

**[Answer]:** A

---

## Question 4: How should amounts be described in the tool's docstring?

The CSV has amounts like "4200" (rupees, no decimal). The model needs to know what the number means.

**Options:**
- A) "amount in rupees" (whole number, no currency symbol) (recommended)
- B) "amount in rupees with two decimal places"
- C) "amount as a float representing rupees"
- D) Other (please describe)

**Recommendation:** A - The CSV has whole numbers, so describe them as rupees without decimals. The model will understand that "4200" means ₹4200.

**[Answer]:** A

---

## Question 5: Should the tool include claims with any status, or filter by status?

The CSV has statuses like "approved" and "pending". Should the tool return all claims, or only certain statuses?

**Options:**
- A) Return all claims regardless of status (recommended)
- B) Return only "approved" claims
- C) Return only "pending" claims
- D) Other (please describe)

**Recommendation:** A - Return everything. The employee might ask "what's the status of my claim?" and needs to see pending ones. The AI model or a future filter can handle status if needed.

**[Answer]:** A

---

## Assumptions

I'm making these assumptions unless you tell me otherwise:

1. **Field names in JSON match the CSV exactly:** The returned JSON will use the same field names as the CSV headers (claim_id, employee_id, expense_date, vendor, category, amount, status, decided_by, submitted_on). The tool takes no inputs; it reads the asker_id from ctx.request_context.meta.asker_id.

2. **Empty fields stay empty:** If a field like "decided_by" is empty in the CSV (for pending claims), it will be an empty string in the JSON, not null or omitted.

3. **No pagination needed:** The tool returns all matching claims in one list. The test data has only a few claims per employee, so this is fine for now.

4. **Sorting by expense_date is "newest first":** The requirement says "newest first", which I interpret as sorting by expense_date in descending order (most recent expense first).

5. **The tool reads the CSV every time:** No caching. For a small CSV this is fine and keeps the tool simple.


