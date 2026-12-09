# Execution Plan - Module 2: RAG over the Handbook

## Files to Change

### 1. `build_index.py` - Add rule splitting logic
**What changes:** Implement `split_into_rules(text)` function (currently raises NotImplementedError).

**Why:** This function parses the cleaned handbook text into individual rule passages that can be embedded and stored in the vector database.

**What it does:**
- Use `RULE_ID_PATTERN.finditer()` to find all rule headings (e.g., `### **FIN-001 Meals**`)
- Extract rule_id (group 1) and title (group 2) from each match
- Capture text from the end of each heading to the start of the next heading (or end of handbook)
- Strip trailing whitespace from each rule's text
- Build full_content as `f"{rule_id} {title}\n\n{text}"`
- Return list of dicts with keys: rule_id, title, text, full_content

### 2. `handbook_search.py` - Add search function
**What changes:** Implement `search(question)` function (currently raises NotImplementedError).

**Why:** This function performs semantic search to find the most relevant handbook passages for a given question.

**What it does:**
- Call `embed_question(question)` to get the question vector
- Call `open_collection()` to get the Chroma collection
- Call `collection.query(query_embeddings=[vector], n_results=TOP_K)`
- Extract metadata, distances from the query result
- Calculate score as `max(0, min(1, 1 - distance))` for each passage
- Build passage dicts with rule_id, title, text, source (from metadata) and score
- Return list of passages ordered by score (best first)

### 3. `handbook_search.py` - Add citation filtering
**What changes:** Implement `found_rule_ids(reply, passages)` function (currently raises NotImplementedError).

**Why:** This function ensures only real rule IDs appear as sources, preventing hallucinated citations.

**What it does:**
- Extract all rule IDs from reply using `RULE_ID.findall(reply)` (matches pattern like FIN-001)
- Build a set of rule IDs from passages for fast lookup
- Filter reply IDs to keep only those in the passages set
- Preserve order of first occurrence (deduplicate)
- Return filtered list

## Tests to Write

No new test files. The locked `tests/test_module2.py` already contains all required tests:
- `test_the_handbook_splits_into_its_12_rules()` - verifies split count and IDs
- `test_each_rule_has_its_id_title_and_text()` - verifies parsing correctness
- `test_the_closest_rule_comes_first()` - verifies search ordering
- `test_passages_are_best_first_with_all_their_fields()` - verifies score and fields
- `test_only_rule_ids_the_search_found_are_kept()` - verifies filtering logic
- `test_a_made_up_rule_is_never_shown_as_a_source()` - verifies end-to-end filtering
- `test_live_the_meal_question_finds_fin_001()` - optional live test (requires index)

## What Will Not Be Done

**No changes to:**
- Download and embedding logic in `build_index.py` (given, already works)
- `open_collection()` and `embed_question()` in `handbook_search.py` (given helpers)
- `handler.py` (already uses our functions correctly)
- `main.py` or `ui/` (no UI changes in this module)
- `tests/test_module2.py` (locked test file)
- `chromadb` version in `pyproject.toml` (stays at 1.5.9)

**No new features:**
- No configuration for TOP_K (uses constant)
- No search filtering by rule category
- No relevance threshold (returns TOP_K regardless of scores)
- No caching of embeddings or search results

## Execution Order

1. Implement `split_into_rules()` in `build_index.py`
2. Implement `search()` in `handbook_search.py`
3. Implement `found_rule_ids()` in `handbook_search.py`
4. Run tests: `uv run pytest tests/test_module2.py`
5. Build index: `uv run build_index.py` (verify "Rules indexed: 12")
6. Manual tests via `ask.py` (verify citations)
7. Run `uv run check.py` (verify all checks pass)

Total work: 3 functions across 2 files, tested against 7 existing tests plus manual verification.
