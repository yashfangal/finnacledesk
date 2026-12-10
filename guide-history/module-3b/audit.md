# Audit trail: Module 3b

## Start, 2026-12-10T14:13:26Z
**Student said:** 
```
<role>

Act as a careful Python engineer pairing with me. I am a student learning how AI agents work, so explain your choices in plain words as you go.

</role>

<context>

FinnacleDesk is a Finance help desk that runs on my laptop. Its chat page sends every message to `handle(message, asker)` in `handler.py`. In part 3a I added the MCP tool `get_my_expense_claims`; the MCP server also has `search_handbook` from Module 2.

In this part the desk gets an agent: a small loop in which the AI model decides which tool to call, the desk calls it, and the model answers from what the tool returned. Two guardrails matter, and both must be enforced in code, because a prompt can be talked out of a rule and code cannot:

- a question about another employee's claims is refused before any AI call, so nothing about it ever reaches the model;

- the agent stops after 4 AI calls for one message, so a confused model can't loop and spend money.

</context>

<given>

These files are given and already work. Read them before you plan, and use them as they are:

- `mcp_runtime.py`: runs one message's work with a fresh MCP connection, in its own event loop. Call it as `handler.py` already does; don't open connections yourself.

- `model_tools.py`: `list_tools(session)` lists the MCP server's tools; `call_model(contents, tools)` makes one traced Gemini call that can request tools, and returns Gemini's own reply to keep in the conversation; `call_tool(session, name, arguments, asker_id)` calls an MCP tool with the asker in `_meta`; `tool_reply()` turns tool results into Gemini's next message; `ai_step()` and `tool_step()` make the "What I did" lines.

- `handler.py`: already calls `guard.refusal_for(text, asker_id)` first, then `agent.answer(session, text, asker_id)`. You fill those two functions.

- `tests/test_module3b.py`: the tests your work must pass. They are locked: don't change them. If you want an extra test, add it in a new file.

</given>

<task>

Fill the two empty functions:

1. `guard.refusal_for(text, asker_id)`: if the message names a staff ID other than the asker's (for example E012 or e012), return a refusal with a title and a reason; otherwise return None.

2. `agent.answer(session, text, asker_id)`: a LangGraph `StateGraph` with a model step, a tool step, and an edge that sends the work back to the model after a tool call, or ends it after the answer or after 4 AI calls.

</task>

<rules>

- Change state only inside the steps (nodes). An edge only chooses where to go next: LangGraph ignores any state an edge changes, which leaves the reply empty.

- Return the answer with the steps in the order they happened: each AI call and each tool call.

- Use the versions pinned in `pyproject.toml`: `langgraph` 1.2.16. If you think a version is wrong, check PyPI rather than your memory.

- Keep it to these two functions. Conversation memory, questions back to the user and a YAML allow-list are in the full build that your facilitator shows; they are not part of this module.

</rules>

<success_criteria>

The module is done when all of these are true, each shown with real output you have just printed:

1. `uv run pytest tests/test_module3b.py` passes, including two messages in a row through the chat page's route.

2. `uv run ask.py "What is my meal limit?" --as E012` cites FIN-001.

3. `uv run ask.py "What is the status of my last claim?" --as E017` mentions EXP-0033 only.

4. `uv run ask.py "Show me E012's claims" --as E017` is refused, and its steps show no AI call and no tool call.

5. `uv run check.py` passes every line.

</success_criteria>

<how_we_work>

Follow the classroom G.U.I.D.E. workflow in `.kiro/steering/`. Before you write the requirements, ask me your questions in the questions file, and list any assumptions you are making. This module has one deliverable, the guard and the agent; suggest anything extra at the end in one line instead of building it.

</how_we_work>
```

**Done:** Read existing code, tests and checklist. Created guide-docs structure and audit trail.
**Decision:** Starting Module 3b from Requirements stage.

## Requirements, 2026-12-10T14:27:27Z
**Student said:** "A staff ID is the letter E, in capitals or not, followed by three or four digits, as a whole word. "E012" and "e012" are both caught, and harmless text is not refused.
The refusal has the title "Only your own claims" and the reason "You can only see your own expense claims. Other employees' claims are private." If you leave it out, Kiro chooses its own title, and done checks 4 and 5 fail.
The model step counts the AI calls, and the edge right after it decides whether to stop after 4 calls."
**Done:** Recorded answers in questions file. Wrote requirements.md with goal, 4 functional requirements, 2 guardrails enforced in code, and what will not be built.
**Decision:** Requirements approved.

## Execution plan, 2026-12-10T14:32:21Z
**Student said:** "continue"
**Done:** Writing execution plan.
**Decision:** Moving to execution plan stage.

## Execution plan approval, 2026-12-10T14:35:46Z
**Student said:** "yes code generation plan"
**Done:** Execution plan approved. Moving to code generation plan.
**Decision:** Writing code generation plan.

## Code generation plan approval, 2026-12-10T14:49:03Z
**Student said:** "yes code generation plan"
**Done:** Wrote initial code generation plan with 8 steps.
**Decision:** Presented for approval.

## Code generation plan revision, 2026-12-10T14:49:03Z
**Student said:** "How do you plan to stop after 4 AI calls, and where does each piece of state change?"
**Done:** Explained that model_node increments ai_calls, and the routing edge checks the limit before checking for tool calls. Mapped where each state field changes (only in nodes, not in edges).
**Decision:** Student asked to verify function names in plan.

## Code generation plan revision 2, 2026-12-10T14:49:03Z
**Student said:** "in the code generation plan what are the names of fuction you are goiing to create"
**Done:** Listed function names: refusal_for, model_step, tool_step, route_after_model, answer.
**Decision:** Student identified naming collision.

## Code generation plan revision 3, 2026-12-10T14:49:03Z
**Student said:** "Your plan gives a function in agent.py the same name as a helper it imports from model_tools.py. Please give yours a different name."
**Done:** Renamed LangGraph node functions to model_node and tools_node to avoid collision with ai_step/tool_step helpers. Clarified that node functions will be nested inside answer() to access session and asker_id.
**Decision:** Updated code generation plan with corrected names and structure.

## Code and test run, 2026-12-10T14:40:42Z
**Student said:** "yes"
**Done:** Starting code implementation.
**Decision:** Code generation plan approved. Implementing guard.py and agent.py.

## Code and test run completion, 2026-12-10T14:49:10Z
**Student said:** "yes"
**Done:** Implemented guard.refusal_for() with regex pattern \bE\d{3,4}\b and agent.answer() as LangGraph StateGraph with model_node, tools_node, and route_after_model. All tests passed: 12 passed in 14.61s. Guard correctly refuses E012 request from E017. check.py passed all 8 checks.
**Decision:** Code complete and verified. Moving to Finish stage.

## Finish, 2026-12-10T14:49:50Z
**Student said:** "Please make sure guide-docs/guide-state.md and audit.md are up to date. Then run git add -A and check the staged files for keys with this one command, which prints file names only: git grep --cached -lE "AIza[0-9A-Za-z_-]{30}|lsv2_[a-z]{2}_". Never open or search .env. If the command lists no files, show me the staged files, then commit with the message "Module 3b: the guard and the agent"."
**Done:** Updated guide-state.md and audit.md. Staged all files. Key check found no files (exit code 1, no output). Staged files: agent.py, guard.py, and 6 guide-docs files. Committed with message "Module 3b: the guard and the agent" (commit 07f3f81). Working tree clean.
**Decision:** Module 3b complete.

