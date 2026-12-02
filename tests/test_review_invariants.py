"""Bounded checks of the actual alignment and workbench implementations."""

from copy import deepcopy
from difflib import SequenceMatcher
from itertools import product

from hypothesis import given, strategies as st

from acceptance_desk import audit
from acceptance_desk.align import _matching_regions
from review_ui.state import set_decision
from workbench.session import Session


def _sequences(alphabet, max_length):
    return [list(items) for length in range(max_length + 1) for items in product(alphabet, repeat=length)]


def test_matching_regions_exhaustive():
    sequences = _sequences(("甲。", "乙。"), 4)
    for original, revised in product(sequences, repeat=2):
        expected = SequenceMatcher(None, original, revised, autojunk=False).get_opcodes()
        assert _matching_regions(original, revised, True) == expected, (original, revised)


@given(st.lists(st.text(alphabet="甲乙 🦀a", max_size=12), max_size=30),
       st.lists(st.text(alphabet="甲乙 🦀a", max_size=12), max_size=20), st.booleans())
def test_prefix_shortcut_preserves_every_alignment_opcode(prefix, tail, swap):
    original, revised = prefix, prefix + tail
    if swap:
        original, revised = revised, original
    expected = SequenceMatcher(None, original, revised, autojunk=False).get_opcodes()
    assert _matching_regions(original, revised, True) == expected


def test_batch_undo_redo_exhaustive():
    revised = "第一处。\n\n第二处。\n\n第三处。"
    report = audit("", revised, mode="rules_only")
    ids = tuple(row["id"] for row in report["changes"])
    assert len(ids) == 3
    selections = _sequences(ids, 3)
    states = ("pending", "accepted", "rejected", "edited")

    for start in product(states, repeat=len(ids)):
        for selected, choice in product(selections, ("accepted", "rejected")):
            session = Session()
            session.load("", revised, report, title="Case", names={}, formats={})
            for cid, status in zip(ids, start):
                decision = set_decision(session.review, cid, status, "Author's edit")
                decision["note"] = f"Note for {cid}"
            original = deepcopy(session.review)
            expected = [cid for cid in dict.fromkeys(selected) if start[ids.index(cid)] == "pending"]

            assert session.batch(selected, choice) == expected, (start, selected, choice)
            changed = deepcopy(session.review)
            for before, after in zip(original["changes"], changed["changes"]):
                if before["id"] not in expected:
                    assert before == after
                    continue
                assert after["decision"]["status"] == choice
                assert after["decision"]["note"] == before["decision"]["note"]
                source = "revised" if choice == "accepted" else "original"
                assert after["decision"]["final_text"] == before[source]["text"]
            assert bool(session.travel("undo")) == bool(expected)
            assert session.review == original
            assert bool(session.travel("redo")) == bool(expected)
            assert session.review == changed


@given(st.lists(st.tuples(st.sampled_from(("```", "~~~", "普通正文", "   ```", "    ~~~")),
                         st.sampled_from(("\n\n", "\n\n\n", "\n \n", "\n\t\n"))),
                min_size=1, max_size=12))
def test_markdown_risk_uses_only_fences_before_each_gap(blocks):
    import re

    from acceptance_desk import layout_differences

    original = "".join(f"{marker} {i}。\n\n" for i, (marker, _) in enumerate(blocks))
    revised = "".join(f"{marker} {i}。{spacing}" for i, (marker, spacing) in enumerate(blocks))
    report = audit(original, revised, mode="rules_only")
    diffs = layout_differences(report, original, revised, markdown=True)
    assert len(diffs) == sum(spacing != "\n\n" for _, spacing in blocks)
    assert not report["changes"]
    for diff in diffs:
        prefix = revised[:diff.revised_pos + len(diff.revised)]
        inside = len(re.findall(r"^ {0,3}(```|~~~)", prefix, re.M)) % 2 == 1
        assert (diff.markdown_risk == "位于 Markdown 代码块内，空白可能有实际含义") == inside


def test_save_confirmation_exhaustive():
    import asyncio
    from unittest.mock import Mock, patch

    import pytest

    pytest.importorskip("nicegui")
    from workbench import saving

    async def check(first_enable, last_enable, early_reply, final_match):
        session = Mock(storage=Mock(filepath="unused.json"))
        with patch.object(saving.ui, "timer"):
            autosave = saving.Autosave(session)
        first_revision = "saved-first" if first_enable else ""
        last_revision = "saved-last" if last_enable else ""
        session.save_enabled = first_enable
        session.saved_revision = first_revision
        autosave.save()

        old_read = asyncio.get_running_loop().create_future()
        started = asyncio.Event()

        async def read_old(*_):
            started.set()
            return await old_read

        with patch.object(saving.run, "io_bound", read_old):
            old_task = asyncio.create_task(autosave._tick())
            await started.wait()
            session.save_enabled = last_enable
            session.saved_revision = last_revision
            autosave.save()
            old_read.set_result(first_revision if early_reply else "wrong")
            await old_task
        assert not autosave.confirmed

        async def read_current(*_):
            return last_revision if final_match else "wrong"

        with patch.object(saving.run, "io_bound", read_current):
            await autosave._tick()
        assert autosave.confirmed == final_match
        if final_match:
            assert autosave.status is (saving.SaveStatus.SAVED if last_enable else saving.SaveStatus.PAGE_ONLY)

    for case in product((False, True), repeat=4):
        asyncio.run(check(*case))
