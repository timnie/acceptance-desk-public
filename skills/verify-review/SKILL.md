---
name: verify-review
description: Check the rewrite alignment, batch decisions, undo and redo, Markdown layout diagnostics, and ownership of asynchronous save confirmations in Acceptance Desk.
---

Run the checks from the repository root.

```sh
uv run --locked --extra web python -m pytest -q tests/test_review_invariants.py tests/test_history_properties.py tests/test_document_properties.py
```

The checks execute the production Python functions. The input space for each exhaustive check is finite.

| Code | Property | Bound |
| --- | --- | --- |
| `acceptance_desk/align.py` · `_matching_regions` | The fast path produces the same opcodes as `SequenceMatcher`. | All 961 ordered pairs of sequences up to length four over two repeated tokens, with repeat anchoring enabled. Hypothesis adds longer common prefixes. |
| `review_ui/state.py` and `workbench/session.py` · `batch` and `travel` | A batch changes only its selected pending items, preserves notes, and round trips through undo and redo. | All 5,120 cases with three changes, four initial decisions per item, ordered selections of length zero through three with repetition, and two batch decisions. One undo and one redo follow each batch. |
| `workbench/saving.py` · `_tick` | A read started for a previous request cannot confirm the current request. | All 16 combinations of two successive save or disable requests, old reads with matching or mismatching markers, and current reads with matching or mismatching markers. The older read finishes first in this check. |
| `acceptance_desk/export.py` · `_layout_list` | Fence status for a layout difference agrees with rescanning the Markdown prefix up to the difference. | Generated documents with up to 12 blocks. Includes mixed markers, supported indentation, different whitespace, and a final gap. |

The common-prefix branch also has an argument for arbitrary input sizes. If the shorter sequence is a prefix, a match at coordinates `(0, 0)` consumes the entire shorter sequence. A longer match is impossible. `SequenceMatcher` breaks length ties by the earliest original position and then the earliest revised position. The remaining opcode is a trailing insertion or deletion, if present. This assumes `autojunk=False`, no junk predicate, and repeat anchoring enabled.

The Markdown fence check also has an argument for all gap positions produced by `_walk`. The revised cursor never moves backward. The end of each revised gap is the end of the prefix used by the previous implementation. The fence pattern only looks for the start of a line, up to three spaces, and three delimiter characters. Truncating at a gap can only remove matches that end later. Toggling for matches with an end at or before the current gap therefore gives the same parity as rescanning each prefix.

A save confirmation has its own identity from creation through the asynchronous read. After the read, only the exact current object can update status. A second request to disable saves has the same disk marker and a distinct request object. A check that compares only marker values fails this case.

An exhaustive check that fails should print or shrink to a small witness. Check that witness against the production entry point before changing the model or assertions. UI events, real disk and browser scheduling, and the complete input space of the document pipeline are outside the finite bounds above.

The comparison baseline is `f0a713c`. For the source last checked with these tests, use the commit that introduced this skill. Update this record after changing an owning function and rerunning the checks, or after changing a stated bound.
