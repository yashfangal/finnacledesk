# Test Report - Module 2: RAG over the Handbook

## Summary

All tests pass. The three functions (`split_into_rules()`, `search()`, `found_rule_ids()`) successfully implement RAG over the handbook. The system correctly:
- Splits the handbook into 12 rules
- Searches by semantic similarity with scored results
- Filters citations to show only real rule IDs

## Test Results

### Unit Tests (Step 4)

**Command:** `uv run pytest tests/test_module2.py -v`

**Result:**
```
================ test session starts ================
platform win32 -- Python 3.12.16, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\Yash Fangal\Workspaces\FinnacleDesk
configfile: pyproject.toml
plugins: anyio-4.16.0, langsmith-0.15.1
collecting ... collecting 7 items                                   collected 7 items                                    
tests\test_module2.py ......s                  [100%]
=========== 6 passed, 1 skipped in 1.30s ============
```

**Status:** ✓ PASS - All 6 non-live tests passed, 1 live test skipped (requires real index)

---

### Index Building (Step 5)

**Command:** `uv run build_index.py`

**Result (last lines):**
```
2026-12-09 16:53:52,155 - __main__ - INFO - ============================================================
2026-12-09 16:53:52,155 - __main__ - INFO - ✓ Index building complete!
2026-12-09 16:53:52,155 - __main__ - INFO -   - Handbook: handbook\finance-policy.md
2026-12-09 16:53:52,155 - __main__ - INFO -   - Index: chroma_data/
2026-12-09 16:53:52,155 - __main__ - INFO -   - Rules indexed: 12
2026-12-09 16:53:52,155 - __main__ - INFO - ============================================================
```

**Status:** ✓ PASS - Handbook indexed with exactly 12 rules

---

### Manual Test 1: Real Rule Citation (Step 6)

**Command:** `uv run ask.py "What is my meal limit?" --as E012`

**Reply excerpt:**
```json
{
  "reply": "Based on the FinWorks handbook, your meal limit depends on your grade (as set out in HR-017) for a meal for FinWorks staff only during business travel or a working day spent on client work (FIN-001):\n\n* Grade 1: ₹1,500 per meal\n* Grade 2: ₹2,000 per meal\n* Grade 3: ₹2,500 per meal",
  "citations": [
    {
      "id": "FIN-001",
      "title": "Meals",
      "text": "A meal for FinWorks staff only...",
      "source": "FinWorks Finance Policy",
      "score": 0.71
    }
  ],
  "confidence": {
    "level": "verified",
    "score": 0.71
  }
}
```

**Verification:**
- ✓ Reply mentions FIN-001 (also mentions HR-017 and FIN-007)
- ✓ Citations list contains FIN-001
- ✓ Citations list shows only FIN-001 (the rule the search found with best score)
- ✓ Confidence level is "verified" (score 0.71 ≥ 0.70)

**Status:** ✓ PASS - Real rule correctly cited

---

### Manual Test 2: Fake Rule Filtering (Step 7)

**Command:** `uv run ask.py "What does rule FIN-099 say?" --as E012`

**Reply excerpt:**
```json
{
  "reply": "The handbook passages provided do not contain any information about rule FIN-099. If you have questions regarding rules not covered in the handbook, please ask the Finance team.",
  "confidence": {
    "level": "unsure",
    "score": 0.75,
    "note": "The answer cites no handbook rule."
  }
}
```

**Verification:**
- ✓ Reply mentions FIN-099
- ✓ No citations appear (the "citations" key is absent from the response)
- ✓ Confidence level is "unsure" with note explaining no rule was cited

**Status:** ✓ PASS - Fake rule correctly filtered out

---

### System Checks (Step 8)

**Command:** `uv run check.py`

**Result:**
```
============================================================
FinnacleDesk - Setup Verification
============================================================
PASS: All .env settings have values
PASS: GET / returns the chat page
PASS: GET /api/employees returns staff list
PASS: POST /api/chat returns reply, steps, usage
PASS: Gemini answers test question
PASS: LangSmith tracing is configured
PASS: handle() returns a reply
PASS: Handbook index exists
============================================================
Results: 8/8 checks passed
✓ All checks passed! FinnacleDesk is ready to use.
```

**Status:** ✓ PASS - All 8 checks passed, including the new handbook index check

---

## Conclusion

All success criteria met:
1. ✓ `uv run pytest tests/test_module2.py` passes (6 passed, 1 skipped)
2. ✓ `uv run build_index.py` ends with "Rules indexed: 12"
3. ✓ Meal limit question cites FIN-001 with correct filtering
4. ✓ FIN-099 question shows no citation for the fake rule
5. ✓ `uv run check.py` passes every line (8/8 checks)

The RAG system is working correctly. The handbook is searchable, citations are accurate, and hallucinated rule IDs are filtered out.
