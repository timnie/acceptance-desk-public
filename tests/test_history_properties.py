"""Regression contracts for audit, restore, export, and scope review."""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from hypothesis import given, settings, strategies as st

from acceptance_desk import audit, document_segments, merge_decisions, validate_report
from acceptance_desk.decisions import ReviewDataError
from acceptance_desk._output import write_new_text
from acceptance_desk.claim_history import relink_evidence
from acceptance_desk.lexicon import default_lexicon_path, find_numbers, load_lexicon
from acceptance_desk.scope_review import Evidence, ReviewIntent, ScopeReviewError, prepare_scope_review
from acceptance_desk.text import normalize
from review_ui import state
from workbench.radar_priority import reference_evidence
from workbench.scope_review import run_scope_review
from workbench.session import Session


PROPERTY = settings(max_examples=100, derandomize=True, deadline=None)
IDENTIFIER = st.text(alphabet="甲乙丙丁é🦀𠮷012xyz", min_size=1, max_size=12)
NOTE = st.text(alphabet="甲乙丙丁é🦀𠮷\n\u0301 012", max_size=24)
POSITIVES = st.integers(min_value=2, max_value=9999)
SIGNS = st.sampled_from(("+", "＋", "-", "－", "−"))
BREAKS = st.sampled_from(("\n", "\r\n", "\r", "\n\n", "\r\n\r\n"))
NOW = "2026-12-01T00:00:00+00:00"
ORIGINAL = "结果来自东区的两次调查。\n\n本结论只适用于东区。"
REVISED = "结果来自东区的两次调查。\n\n本结论适用于全市。"


@PROPERTY
@given(IDENTIFIER, BREAKS, st.booleans())
def test_utf8_bom_crlf_and_code_point_spans(token, newline, bom):
    pair = tuple(f"{token}🦀{newline}{newline}观测窗口内共有{n}份样本。"
                 for n in (38, 47))
    encoded = tuple(("\ufeff" if bom else "") + item for item in pair)
    decoded = tuple(state.decode_upload(item.encode("utf-8")) for item in encoded)
    assert decoded == pair
    before, after = map(normalize, decoded)
    report = audit(*decoded, mode="rules_only")
    assert not validate_report(report, before, after)
    for row in report["changes"]:
        for name, source in (("original", before), ("revised", after)):
            span = row[name]
            left = len(source[:span["start"]].encode("utf-8"))
            right = len(source[:span["end"]].encode("utf-8"))
            assert span["text"] == source.encode("utf-8")[left:right].decode("utf-8")


@PROPERTY
@given(st.one_of(st.none(), st.booleans(), st.integers(), st.binary(), st.lists(st.text())), st.booleans())
def test_audit_refuses_non_text_without_coercion(value, original_side):
    pair = (value, "改稿。") if original_side else ("原稿。", value)
    with pytest.raises(ValueError, match="文本"):
        audit(*pair, mode="rules_only")


@PROPERTY
@given(st.sampled_from(("gap", "version", "words", "pattern")), POSITIVES)
def test_lexicon_invalid_toml_values_fail_at_loading(field, number):
    text = default_lexicon_path().read_text(encoding="utf-8")
    lines = text.splitlines()
    if field == "gap":
        bad = [f"max_gap = {-number}" if line.startswith("max_gap =") else line for line in lines]
    elif field == "version":
        bad = [f"version = {number}" if line.startswith("version =") else line for line in lines]
    elif field == "words":
        bad = [f"words = {number}" if line.startswith("words =") else line for line in lines]
    else:
        bad = [f"numbers = {number}" if line.startswith("numbers =") else line for line in lines]
    assert bad != lines
    with TemporaryDirectory() as path:
        test_lexicon = Path(path) / "test.toml"
        test_lexicon.write_text("\n".join(bad) + "\n", encoding="utf-8")
        with pytest.raises(ValueError):
            load_lexicon(test_lexicon)


@PROPERTY
@given(POSITIVES, SIGNS, st.booleans(), POSITIVES)
def test_numeric_sign_survives_normalization_and_citation_is_excluded(number, sign, wide, ref):
    form = str(number)
    if wide:
        form = form.translate(str.maketrans("0123456789", "０１２３４５６７８９"))
    expected = ("+" if sign in "+＋" else "-") + str(number) + "%"
    assert find_numbers(f"有关报告[{ref}]指出增长率是{sign}{form}％。", load_lexicon()) == [expected]


@PROPERTY
@given(IDENTIFIER, NOTE, st.sampled_from(("id", "hash", "delete", "span", "decision", "encoding")))
def test_bad_saved_review_cannot_mutate_session_or_storage(token, note, corruption):
    before, after = f"{token}的结论可能成立。", f"{token}的结论已经成立。"
    report = audit(before, after, mode="rules_only")
    session = Session({})
    session.load(before, after, report, title="抽样验收", names={}, formats={})
    cid, = session.order
    session.batch([cid], "rejected")
    state.set_note(session.review, cid, note)
    session.persist()
    snapshot = copy.deepcopy(vars(session))
    saved = json.loads(state.export_review(session.review, now=NOW))
    record = saved["changes"][0]
    if corruption == "id":
        record["id"] = "wrong"
    elif corruption == "hash":
        saved["document"]["revised_sha256"] = "0" * 64
    elif corruption == "delete":
        saved["changes"].clear()
    elif corruption == "span":
        record["original"]["start"] = -1
    elif corruption == "decision":
        record["decision"]["final_text"] += "伪造"
    raw = b"\xff" if corruption == "encoding" else json.dumps(saved)
    with pytest.raises(state.ReviewError):
        session.restore(raw)
    assert vars(session) == snapshot


@PROPERTY
@given(IDENTIFIER, NOTE, st.sampled_from(("accepted", "rejected", "edited")))
def test_one_decision_and_annotation_roundtrip_through_undo_and_redo(token, note, decision):
    before, after = f"{token}有七份有效答卷。", f"{token}有九份有效答卷。"
    report = audit(before, after, mode="rules_only")
    session = Session({})
    session.load(before, after, report, title="撤销", names={}, formats={})
    cid, = session.order
    initial = copy.deepcopy(session.review)
    session.record([cid], "裁决")
    state.set_decision(session.review, cid, decision, f"{token}共有十份有效答卷。", now=NOW)
    state.set_note(session.review, cid, note)
    decided = copy.deepcopy(session.review)
    session.travel("undo")
    assert session.review == initial
    session.travel("redo")
    assert session.review == decided
    session.travel("undo")
    session.record([cid], "新操作")
    state.set_note(session.review, cid, "新备注")
    assert session.travel("redo") is None


@PROPERTY
@given(POSITIVES, st.booleans(), st.sampled_from(("\n\n", "\r\n\r\n")))
def test_moved_citation_has_no_reference_change_and_needs_no_model(reference, swap, separator):
    citation = f"[{reference}]"
    old = separator.join((f"理论甲的前文内容依据本次观察{citation}。", "理论乙的后文内容分析问卷反馈。"))
    new = separator.join(("理论甲的前文内容依据本次观察。", f"理论乙的后文内容分析问卷反馈{citation}。"))
    if swap:
        old, new = new, old
    report = audit(old, new, mode="rules_only")
    assert not reference_evidence(old, new, report["changes"])
    assert all(row["decision"]["status"] == "pending" for row in report["changes"])


def _request(intent):
    report = audit(ORIGINAL, REVISED, mode="rules_only")
    return report, prepare_scope_review(report, ORIGINAL, REVISED, (ReviewIntent("i1", intent),))


@PROPERTY
@given(IDENTIFIER, st.sampled_from(("left", "right", "intent", "empty selection")))
def test_model_request_version_rejects_replay(token, mutation):
    report, old = _request(f"保留限定{token}。")
    before = copy.deepcopy(report)
    left = ORIGINAL + f"\n\n{token}。" if mutation == "left" else ORIGINAL
    right = REVISED + f"\n\n{token}。" if mutation == "right" else REVISED
    intent = f"不保留限定{token}。" if mutation == "intent" else f"保留限定{token}。"
    version = prepare_scope_review(audit(left, right, mode="rules_only"), left, right,
                                   (ReviewIntent("i1", intent),), unit_ids=() if mutation == "empty selection" else None)
    assert old.request_id != version.request_id
    assert old.matches(ORIGINAL.replace("\n", "\r\n"), REVISED, (ReviewIntent("i1", f"保留限定{token}。"),))
    with pytest.raises(ScopeReviewError, match="版本"):
        version.parse_reply(json.dumps({"request_id": old.request_id, "skill_version": old.skill_version, "findings": []}))
    assert report == before


@PROPERTY
@given(IDENTIFIER, st.booleans())
def test_late_model_response_is_discarded_before_reply_parsing(token, valid_json):
    report, request = _request(f"保留限定{token}。")
    before = copy.deepcopy(report)
    current = True

    class Connection:
        async def generate(self, prompt, *, timeout):
            nonlocal current
            assert prompt == request.prompt and timeout == 5
            current = False
            if valid_json:
                return json.dumps({"request_id": request.request_id, "skill_version": request.skill_version, "findings": []})
            return "失效文档的回复"

    with pytest.raises(ScopeReviewError, match="旧结果已丢弃"):
        asyncio.run(run_scope_review(Connection(), request, is_current=lambda: current, timeout=5))
    assert report == before


@PROPERTY
@given(IDENTIFIER, st.integers(min_value=2, max_value=5))
def test_ambiguous_evidence_cannot_be_reused_as_a_certain_location(token, copies):
    quote = f"项目范围仅限东区{token}。"
    other = "另一组依据。"
    previous = f"{other}\n\n{quote}"
    evidence = Evidence("revised", "r2", len(other) + 2, len(previous), quote, "claim")
    result = relink_evidence(previous, "\n\n".join([quote] * copies + [other]), evidence)
    assert result.status == "ambiguous"
    assert result.start is None and result.end is None


@PROPERTY
@given(IDENTIFIER, NOTE, st.sampled_from(("existing", "soft link", "hard link", "dangling")))
def test_exclusive_output_does_not_overwrite_or_follow_links(token, note, target):
    with TemporaryDirectory() as path:
        folder = Path(path)
        source, output = folder / "源稿.txt", folder / "报告.json"
        source.write_bytes(token.encode("utf-8"))
        if target == "existing":
            output.write_bytes(source.read_bytes())
        elif target == "soft link":
            output.symlink_to(source)
        elif target == "hard link":
            output.hardlink_to(source)
        else:
            output.symlink_to(folder / "missing")
        with pytest.raises(FileExistsError):
            write_new_text(output, note)
        assert source.read_bytes() == token.encode("utf-8")
        assert not (folder / "missing").exists()
        if target == "existing":
            assert output.read_bytes() == token.encode("utf-8")


@PROPERTY
@given(IDENTIFIER, NOTE, st.sampled_from(("offset", "text", "missing", "decision")))
def test_audit_derivations_reject_corrupt_reports(token, note, mutation):
    before, after = f"{token}的结论可能成立。", f"{token}的结论已经成立。"
    report = audit(before, after, mode="rules_only")
    row, = report["changes"]
    state.set_note(report, row["id"], note)
    clean = copy.deepcopy(report)
    bad = copy.deepcopy(report)
    row, = bad["changes"]
    if mutation == "offset":
        row["original"]["end"] += 1
    elif mutation == "text":
        row["revised"]["text"] += "异文"
    elif mutation == "missing":
        bad["changes"].clear()
    else:
        row["decision"]["status"] = "auto_passed"
    for api in (document_segments, merge_decisions):
        with pytest.raises(ReviewDataError):
            api(bad, before, after)
    assert document_segments(report, before, after)
    assert report == clean


@PROPERTY
@given(st.lists(st.booleans(), min_size=1, max_size=40))
def test_navigation_selects_first_pending_and_builds_one_index(reviewed):
    class CountedSession(Session):
        index_builds = 0

        @property
        def by_id(self):
            self.index_builds += 1
            return super().by_id

    session = CountedSession({})
    before = "\n\n".join(f"记录编号{i}的问卷结果可能成立。" for i, _ in enumerate(reviewed))
    after = "\n\n".join(f"记录编号{i}的问卷结果已经成立。" for i, _ in enumerate(reviewed))
    session.load(before, after, audit(before, after, mode="rules_only"), title="导航", names={}, formats={})
    assert len(session.order) == len(reviewed)
    for cid, decided in zip(session.order, reviewed):
        if decided:
            state.set_decision(session.review, cid, "accepted", now=NOW)
    session.index_builds = 0
    session._reset_navigation()
    assert session.index_builds == 1
    first_pending = next((i for i, decided in enumerate(reviewed) if not decided), 0)
    assert session.cur == session.order[first_pending]


@PROPERTY
@given(IDENTIFIER, st.sampled_from(("error", "changed", "superseded")))
def test_autosave_requires_current_disk_confirmation_and_recovers(token, disturbance):
    pytest.importorskip("nicegui")
    from unittest.mock import Mock, patch

    from workbench import saving
    from workbench.session import STORE_KEY

    class Disk(dict):
        pass

    with TemporaryDirectory() as path:
        disk = Disk()
        disk.filepath = Path(path) / "state.json"
        session = Session(disk)
        old, new = "研究可能有效。", "研究有效。"
        session.load(old, new, audit(old, new, mode="rules_only"), title="保存", names={}, formats={})
        cid, = session.order
        session.drafts[cid] = token
        with patch.object(saving.ui, "timer", return_value=Mock()):
            autosave = saving.Autosave(session)
        autosave.save()
        assert not autosave.confirmed

        async def stale_response(function, file):
            previous = autosave.confirm_revision
            if disturbance == "error":
                raise OSError("disk read failed")
            if disturbance == "changed":
                autosave.changed()
            else:
                autosave.save()
            return previous

        async def latest_response(function, file):
            return function(file)

        with patch.object(saving.run, "io_bound", stale_response):
            asyncio.run(autosave._tick())
        assert not autosave.confirmed and session.drafts[cid] == token
        autosave.save()
        disk.filepath.write_text(json.dumps(disk), encoding="utf-8")
        with patch.object(saving.run, "io_bound", latest_response):
            asyncio.run(autosave._tick())
        assert autosave.confirmed
        assert disk[STORE_KEY]["workspace"]["drafts"][cid] == token


@PROPERTY
@given(st.lists(st.tuples(st.integers(0, 1), st.integers(0, 1), st.integers(0, 1)),
                min_size=1, max_size=18), st.booleans())
def test_eval_metrics_and_hash_use_the_same_file_snapshot(predictions, reverse):
    import csv
    import hashlib
    from unittest.mock import patch

    from experiments.compare import compare_schemes

    with TemporaryDirectory() as path:
        root = Path(path)
        files = {"base": root / "base.csv", "full": root / "full.csv"}
        manifest = root / "manifest.json"
        ids = [("p1", f"c{index}") for index, _ in enumerate(predictions)]
        manifest.write_text(json.dumps({"manifest_version": "1", "sampling": "census", "items": [
            {"document_id": doc, "change_id": change} for doc, change in ids]}), encoding="utf-8")
        for column, path in enumerate(files.values(), 1):
            rows = [(*item, scores[0], scores[column]) for item, scores in zip(ids, predictions)]
            with path.open("w", encoding="utf-8-sig", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(("document_id", "change_id", "needs_review", "predicted_review"))
                writer.writerows(rows[::-1] if reverse and column == 2 else rows)
        read_bytes = Path.read_bytes
        snapshots = {p: read_bytes(p) for p in (manifest, *files.values())}
        reads = []

        def rewrite_after_first_read(path):
            raw = read_bytes(path)
            if path in snapshots:
                reads.append(path)
                path.write_bytes(b"source changed after first read")
            return raw

        with patch.object(Path, "read_bytes", rewrite_after_first_read):
            actual = compare_schemes(files, baseline="base", sampling="census", manifest=manifest)
        assert len(reads) == len(snapshots) and set(reads) == set(snapshots)
        for name, path in files.items():
            assert actual["schemes"][name]["predictions_sha256"] == hashlib.sha256(snapshots[path]).hexdigest()
        assert actual["schemes"]["full"]["vs_baseline"]["overall"]["net_push_change"] == sum(
            new - old for _, old, new in predictions
        )


@PROPERTY
@given(IDENTIFIER, st.sampled_from(("auto", "full")))
def test_missing_optional_models_are_not_a_dependency_of_rules(token, mode):
    with TemporaryDirectory() as path:
        old, new = f"{token}研究可能有效。", f"{token}研究有效。"
        missing = Path(path) / "missing"
        if mode == "auto":
            with pytest.warns(RuntimeWarning, match="rules_only"):
                report = audit(old, new, mode=mode, model_cache=missing)
            assert report["run"]["mode"] == "rules_only"
            assert report["run"]["models"] is None
            assert not validate_report(report, old, new)
        else:
            with pytest.raises(RuntimeError, match="模型不可用"):
                audit(old, new, mode=mode, model_cache=missing)
        assert not missing.exists()


@PROPERTY
@given(st.sampled_from(("short", "long")),
       st.permutations(("zh-CN", "zh-TW", "en")),
       st.sampled_from(("none", "note", "draft", "edited", "round")),
       st.sampled_from(("accepted", "rejected")), IDENTIFIER)
def test_example_language_keeps_simple_decisions_and_protects_author_work(
    kind, languages, work, decision, token,
):
    pytest.importorskip("nicegui")
    from workbench.app import apply_example_language, can_switch_example_language, load_example

    source, target, _ = languages
    title, names, texts = load_example(kind, source)
    session = Session()
    session.load(texts["original"], texts["revised"], audit(*texts.values(), mode="rules_only"),
                 title=title, names=names, formats={})
    cid = session.order[0]
    state.set_decision(session.review, cid, decision, now=NOW)
    if work == "note":
        state.set_note(session.review, cid, token)
    elif work == "draft":
        session.drafts[cid] = token
    elif work == "edited":
        state.set_decision(session.review, cid, "edited", token, now=NOW)
    elif work == "round":
        session.rounds.append({})
    assert can_switch_example_language(session) == (work == "none")
    if work == "none":
        new_title, new_names, new_texts = load_example(kind, target)
        apply_example_language(session, kind, target, audit(*new_texts.values(), mode="rules_only"),
                               new_title, new_names, new_texts)
        assert session.original == new_texts["original"] and session.revised == new_texts["revised"]
        assert session.by_id[cid]["decision"]["status"] == decision


@PROPERTY
@given(st.integers(min_value=1, max_value=8))
def test_old_confirmation_cannot_confirm_a_later_disable_request(intervening_saves):
    pytest.importorskip("nicegui")
    from unittest.mock import Mock, patch

    from workbench import saving

    storage = Mock(filepath="unused.json")
    session = Mock(save_enabled=False, storage=storage)
    with patch.object(saving.ui, "timer"):
        autosave = saving.Autosave(session)
    autosave.save()

    async def read_older_absence(function, file):
        for _ in range(intervening_saves):
            session.save_enabled = True
            session.saved_revision = "revision-written-to-disk"
            autosave.save()
        session.save_enabled = False
        autosave.save()
        return ""  # This absence was observed before a newer revision reached disk.

    with patch.object(saving.run, "io_bound", read_older_absence):
        asyncio.run(autosave._tick())
    assert not autosave.confirmed


@PROPERTY
@given(st.sampled_from(("short", "long")), st.sampled_from((None, "zh-CN", "zh-TW", "en")))
def test_example_menu_opens_the_chosen_document_in_the_active_language(kind, language):
    pytest.importorskip("nicegui")
    from unittest.mock import patch

    from nicegui import ui
    from workbench import import_page
    from workbench.app import import_view
    from workbench.sample_documents import load_example

    loaded = []
    session = Session({})
    options = {} if language is None else {"interface_language": lambda: language}
    with ui.column() as page:
        import_view(session, lambda message: loaded.append(session.title), **options)
    label = "短文示例" if kind == "short" else "长文示例"
    control = next(element for element in page.descendants() if getattr(element, "content", None) == label)
    assert control.props["tag"] == "button"
    click = next(event.handler for event in control._event_listeners.values() if event.type == "click")

    async def local_audit(function, original, revised):
        return function(original, revised)

    async def open_example():
        with page:
            await click()

    with patch.object(import_page.run, "io_bound", local_audit):
        asyncio.run(open_example())
    title, names, texts = load_example(kind, language or "zh-CN")
    assert session.original == texts["original"] and session.revised == texts["revised"]
    assert session.names == names
    assert loaded == [title]
    page.delete()


@PROPERTY
@given(st.lists(st.sampled_from(("decided", "inspected", "exported")), max_size=20),
       st.sampled_from((None, "short", "long")), st.booleans())
def test_restored_walkthrough_records_only_the_ordered_user_actions(actions, example, returning):
    pytest.importorskip("nicegui")
    from workbench.guidance import WALKTHROUGH_KEY, WalkthroughState

    storage = {WALKTHROUGH_KEY: "done"} if returning else {}
    walkthrough = WalkthroughState(storage)
    assert walkthrough.enter_workbench(has_changes=True, sample_kind=example) is not returning
    for end, action in enumerate(actions, start=1):
        walkthrough.record(action)
        completed = 0
        remaining = iter(actions[:end])
        for target in ("decided", "inspected", "exported"):
            if target not in remaining:
                break
            completed += 1
        assert walkthrough.stage == (None if returning else ("decide", "inspect", "export", "done")[completed])
        assert (storage.get(WALKTHROUGH_KEY) == "done") == (returning or completed == 3)


@PROPERTY
@given(IDENTIFIER, st.sampled_from(("old-word", "not-zip", "missing-document", "malformed", "oversized")),
       st.sampled_from(("原稿", "改稿")))
def test_word_import_diagnostics_have_complete_translations(filename, failure, side):
    import ast
    import re
    from io import BytesIO
    from unittest.mock import patch
    from zipfile import ZipFile

    name = filename + (".doc" if failure == "old-word" else ".docx")
    package = BytesIO()
    with ZipFile(package, "w") as archive:
        if failure in ("malformed", "oversized"):
            archive.writestr("word/document.xml", b"<w:document>")
    data = b"text instead of ZIP" if failure == "not-zip" else package.getvalue()
    max_bytes = 1 if failure == "oversized" else state._DOCX_MAX_XML_BYTES
    with patch.object(state, "_DOCX_MAX_XML_BYTES", max_bytes), pytest.raises(state.ReviewError) as caught:
        state.read_upload(data, name, side)

    source = Path(__file__).resolve().parents[1] / "workbench/assets/locale/messages.js"
    entries = ast.literal_eval(source.read_text(encoding="utf-8").split("export const messages =", 1)[1].strip().rstrip(";"))
    template = str(caught.value).replace(name, "{value}")
    if template.startswith(side):
        template = "{label}" + template[len(side):]
    slots = sorted(re.findall(r"\{\w+\}", template))
    english_label = {"原稿": "Original", "改稿": "Revised"}[side]
    translations = next(row[1:] for row in entries if row[0] == template)
    for label, translated in zip((side, english_label), translations, strict=True):
        assert sorted(re.findall(r"\{\w+\}", translated)) == slots
        rendered = translated.replace("{value}", name).replace("{label}", label)
        assert name in rendered
