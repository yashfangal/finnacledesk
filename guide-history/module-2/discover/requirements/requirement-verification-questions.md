# Requirement Verification Questions - Module 2

## Question 1: Rule text boundaries
When parsing the handbook, each rule starts with a heading like "### **FIN-001 Meals**" and continues until the next heading. Should the rule's text include any blank lines at the end before the next heading, or should we strip all trailing whitespace?

**Options:**
- A. Strip all trailing whitespace from each rule's text *(Recommended)*
- B. Keep one blank line at the end of each rule
- C. Keep all whitespace exactly as it appears
- D. Other (please describe)

**Reasoning:** Option A is cleanest and most consistent. Blank lines between sections are formatting artifacts, not part of the rule content.

[Answer]: A

---

## Question 2: Score calculation precision
The score is calculated as `1 - cosine_distance`. If the distance is negative or greater than 2 (which shouldn't happen with cosine distance, but could occur with data issues), should we clamp the score strictly to [0, 1]?

**Options:**
- A. Yes, clamp using `max(0, min(1, 1 - distance))` *(Recommended)*
- B. No, trust that cosine distance is always in [0, 2]
- C. Raise an error if the score is outside [0, 1]
- D. Other (please describe)

**Reasoning:** Option A is defensive programming. Clamping ensures the score is always valid even if Chroma returns unexpected values.

[Answer]: A

---

## Question 3: Rule ID extraction order
When extracting rule IDs from Gemini's reply that match the search results, if the reply mentions the same rule ID multiple times (e.g., "FIN-001 covers meals (FIN-001)"), should we include it once or preserve duplicates?

**Options:**
- A. Include each rule ID only once, at its first occurrence *(Recommended)*
- B. Include duplicates in the order they appear
- C. Include each rule ID only once, sorted by search score
- D. Other (please describe)

**Reasoning:** Option A matches the requirement "in the order the reply first names them" and avoids showing duplicate citations in the UI.

[Answer]: A

---

## Question 4: Case sensitivity for rule IDs
When matching rule IDs in the reply against those in the search results, should we do case-sensitive matching (FIN-001 ≠ fin-001) or case-insensitive?

**Options:**
- A. Case-sensitive matching *(Recommended)*
- B. Case-insensitive matching
- C. Normalize to uppercase before comparing
- D. Other (please describe)

**Reasoning:** Option A is safest. The handbook uses consistent uppercase (FIN-001), and Gemini should preserve it. If Gemini writes "fin-001" it's a different string.

[Answer]: A
---

## Question 5: Empty search results
If the search returns no passages (which shouldn't happen with TOP_K=5 on a 12-rule handbook, but could with an empty index), should `found_rule_ids()` return an empty list?

**Options:**
- A. Yes, return an empty list *(Recommended)*
- B. Raise an error
- C. Return None
- D. Other (please describe)

**Reasoning:** Option A is consistent with "an ID the search didn't find is never returned." If nothing was found, the list is empty.

[Answer]: D "Return an empty list only when the search finds nothing. If the index hasn't been built, the given open_collection() raises a clear error asking to run build_index.py, and search() doesn't catch that error, so I see it."


---

## Assumptions

1. **Handbook structure is consistent:** Every rule follows the pattern `### **RULE-ID Title**` exactly as shown by `RULE_ID_PATTERN`.

2. **No nested headings:** Rules are only level-3 headings (`###`), and there are no level-4 or deeper headings within a rule that would confuse the splitting logic.

3. **Chroma collection exists before search:** The `open_collection()` function will raise `FileNotFoundError` if the index doesn't exist, and we don't need to handle that in `search()`.

4. **Embedding succeeds:** The `embed_question()` function always returns a valid list of floats; we don't need error handling for embedding failures in `search()`.

5. **TOP_K is a constant:** We use the given `TOP_K=5` constant; the function doesn't need a parameter to override it.

6. **Rule IDs are unique:** Each rule ID appears exactly once in the handbook, so we don't need to handle duplicate rule IDs in different sections.


ENSURE If the index hasn't been built, the given open_collection() raises a clear error asking to run build_index.py, and search() doesn't catch that error, so you see it.