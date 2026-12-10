# Requirements Verification Questions: Module 4

## Question 1: Handling claims exactly at the deadline boundary
When a claim is exactly 30 days old (the max_age_days limit), should it pass or fail FIN-003?

A. Pass (30 days is within the limit)  
B. Fail (only claims under 30 days pass)  
C. Go to manager review  
D. Other (please describe)

**Recommended:** A  
**Why:** The docstring says "at most max_age_days old passes (30 days passes, 31 fails)" and the test `test_thirty_days_old_passes()` confirms this.

[Answer]: A

---

## Question 2: Check order when multiple rules fail
If a claim is both a duplicate AND past the deadline, which rule should decide_by report?

A. FIN-008 (duplicate check comes first in logic)  
B. FIN-003 (deadline check comes first in logic)  
C. Both, separated by a delimiter  
D. Other (please describe)

**Recommended:** A  
**Why:** The test `test_a_duplicate_wins_over_the_deadline()` expects "FIN-008" when both fail, so duplicates must be checked first.

[Answer]: A

---

## Question 3: Grade field format in the claim
If a grade field is an empty string, should we:

A. Treat it as "no grade known" and send to manager review  
B. Default it to grade "1" (lowest)  
C. Raise an error  
D. Other (please describe)

**Recommended:** A  
**Why:** The docstring says "grade (a text such as '3', or '' if unknown)" and the test `test_no_known_limit_for_the_grade_goes_to_the_manager()` confirms empty grade goes to manager review.

[Answer]: A

---

## Question 4: Date comparison implementation
The expense_date in claim arrives as a string "YYYY-MM-DD", but the rule says compare as date objects. Should we:

A. Parse the string to datetime.date for comparison  
B. Keep as string and do text comparison  
C. Assume it arrives already as a date object  
D. Other (please describe)

**Recommended:** A 
**Why:** The rule explicitly says "Compare dates as dates (datetime.date), never as text" and the claim docstring shows expense_date as "YYYY-MM-DD" text.

[Answer]: A

---

## Question 5: Vendor normalization details
When normalizing vendors for duplicate detection, should we:

A. Convert to lowercase and collapse multiple spaces to single space, then strip  
B. Only remove capitals but keep spacing as-is  
C. Remove all spaces entirely  
D. Other (please describe)

**Recommended:** A  
**Why:** The test shows "CAFE AROMA" matching "Cafe  Aroma " (with extra spaces), so we need to handle both case and multiple spaces. Standard normalization is lowercase + collapse + strip.

[Answer]: A

---

## Question 6: Earlier claims date format
Do the earlier_claims have expense_date as text strings or date objects?

A. Text strings "YYYY-MM-DD"  
B. datetime.date objects  
C. Could be either, should handle both  
D. Other (please describe)

**Recommended:** A  
**Why:** The test file passes dictionaries with string dates like `{"vendor": "...", "expense_date": "2026-12-07"}`, matching the format used throughout the system.

[Answer]: A

---

## Assumptions

1. **Rules are applied in order FIN-001, FIN-003, FIN-008:** The checks list in the return value should reflect this order, as shown in `test_a_claim_that_passes_all_three_rules_is_approved()`.

2. **Each check must include "checked" field:** Every check dict must have a "checked" field describing what was compared, as verified by `test_each_check_says_what_was_compared()`.

3. **The function is pure:** No side effects, no external calls. All inputs arrive as parameters, making the function easy to test and reason about.

4. **Manager review is the safe default:** When uncertain (unknown grade, over limit, any edge case), route to "manager_review" with decided_by "", never to "approved".

5. **Date arithmetic uses calendar days:** The age calculation is `(today - expense_date).days`, counting calendar days not business days.
