# Requirements verification questions: Module 3b

## Question 1: Staff ID pattern matching
When matching staff IDs (E012, e012), should the guard check:
- **A) Exact pattern only** - E followed by exactly 3 digits (E012, e012), case-insensitive
- B) Flexible pattern - E followed by 2-4 digits (E12, E012, E0012)
- C) Word boundary check - Only match when E012 appears as a separate word
- D) Other (please describe)

**Recommended:** A
**Why:** The tests show E012 and e012 specifically. A simple, exact pattern (E + 3 digits) is clear and matches what employees use.

[Answer]:  D. The letter E, in capitals or not, followed by three or four digits, as a whole word.

---

## Question 2: Multiple staff IDs in one message
If a message mentions multiple staff IDs, what should the guard do?
- **A) Refuse if ANY staff ID is not the asker's**
- B) Refuse only if ALL staff IDs are not the asker's
- C) Count how many are different and refuse if more than a threshold
- D) Other (please describe)

**Recommended:** A
**Why:** The security guardrail is that employees can only see their own claims. If even one other ID appears, the message should be refused.

[Answer]: A - Refuse if ANY staff ID is not the asker's. A

---

## Question 3: LangGraph state structure
What should the agent's state TypedDict contain?
- **A) Minimal: conversation (list), reply (str), steps (list), usage counters, tool_results (list), ai_calls (int)**
- B) Separate fields for each counter (input_tokens, output_tokens, etc.)
- C) Include session and asker_id in state
- D) Other (please describe)

**Recommended:** A
**Why:** The return dict shows what's needed. Keeping conversation and results in state lets both steps update them. Session and asker_id can be passed separately since they don't change.

[Answer]: A, including tokens

---

## Question 4: When the model stops asking for tools
After the model gives a text answer (no tool calls), the agent should:
- **A) End immediately and return that answer**
- B) Check if MAX_AI_CALLS was reached first, then return
- C) Always make one more AI call to confirm
- D) Other (please describe)

**Recommended:** A
**Why:** When the model gives text, the conversation is done. The ai_calls check matters when it asks for tools but has hit the limit.

[Answer]: Modified - The model step increments ai_calls. The edge right after the model step checks: if ai_calls >= 4, stop even if tools were requested; if no tools requested, stop; otherwise continue to tool step. A

---

## Question 5: Tool errors
If a tool call fails (raises an exception), the agent should:
- **A) Pass the error message back to the model in the tool result, let it try to answer or ask for another tool**
- B) Stop immediately and return an error response
- C) Retry the same tool once
- D) Other (please describe)

**Recommended:** A
**Why:** `tool_reply()` in model_tools.py handles exceptions by putting the error in the response. The model can explain the problem or try a different approach.

[Answer]: A 

---

## Question 6: Refusal message tone
When refusing a message about another employee's ID, the refusal should:
- **A) Be direct and security-focused: "You can only view your own expense claims."**
- B) Be apologetic: "Sorry, I'm unable to show you another employee's information."
- C) Explain the rule in detail with reasons
- D) Other (please describe)

**Recommended:** A
**Why:** Clear and professional. Employees understand the boundary without over-explanation.

[Answer]: A

---
7. What happens at 4 AI calls? 
answer: "Stop, even if there is no reply yet. The given handler.py turns an empty reply into 'Please contact the Finance team'."


## Assumptions

1. **Staff ID format:** The pattern is `\bE\d{3,4}\b` (case-insensitive word boundary check). This matches E012, e012, E0127, but not "E12" or "E" inside another word.

2. **The agent runs in one turn:** The returned result includes everything that happened in that turn. There's no multi-turn conversation memory within one message (though history could come later).

3. **Tool timing is tracked:** The model_tools helpers already measure seconds for each call. The agent sums them for the usage report.

4. **LangGraph nodes are async:** Since the helpers (call_model, call_tool) are async, the graph nodes will be async functions.

5. **The routing edge is a function:** LangGraph lets the edge be a function that inspects state and returns the next node's name or END.

6. **The 4-call limit is enforced in the edge:** The model step increments ai_calls; the edge checks if we've hit MAX_AI_CALLS and stops even if the model requested more tools.

