"""首次引导状态机、工作台实操引导与多语言词条的行为测试。"""

import importlib.util
import subprocess
import sys

import pytest

from workbench.guidance import GUIDE_KEY, WALKTHROUGH_KEY, WalkthroughState


def test_walkthrough_advances_only_on_matching_real_actions_and_persists():
    storage: dict[str, str] = {}
    state = WalkthroughState(storage)

    assert state.enter_workbench(has_changes=True, sample_kind="short") is True
    assert state.stage == "decide"
    assert state.step_status("decide") == "current"
    assert state.step_status("inspect") == "upcoming"

    assert state.record("inspected") is False
    assert state.record("exported") is False
    assert state.stage == "decide"

    assert state.record("decided") is True
    assert state.stage == "inspect"
    assert state.step_status("decide") == "done"
    assert state.step_status("inspect") == "current"
    assert WALKTHROUGH_KEY not in storage

    assert state.record("decided") is False
    assert state.record("inspected") is True
    assert state.stage == "export"
    assert state.step_status("inspect") == "done"
    assert state.step_status("export") == "current"

    assert state.record("exported") is True
    assert state.stage == "done"
    assert storage[WALKTHROUGH_KEY] == "done"
    assert all(state.step_status(step) == "done" for step in ("decide", "inspect", "export"))


def test_walkthrough_skips_for_returning_user_unless_explicitly_requested():
    storage = {WALKTHROUGH_KEY: "done"}
    state = WalkthroughState(storage)

    assert state.enter_workbench(has_changes=True, sample_kind=None) is False
    assert state.stage is None

    state.request_on_next_enter(sample_kind="short")
    assert state.enter_workbench(has_changes=True, sample_kind="short") is True
    assert state.stage == "decide"
    assert state.is_sample is True


def test_walkthrough_stays_hidden_without_changes_and_supports_dismiss_and_restart():
    storage: dict[str, str] = {}
    state = WalkthroughState(storage)

    assert state.enter_workbench(has_changes=False, sample_kind=None) is False
    assert state.stage is None

    assert state.enter_workbench(has_changes=True, sample_kind="long") is True
    state.dismiss()
    assert state.stage is None
    assert storage[WALKTHROUGH_KEY] == "done"

    assert state.restart(has_changes=True, sample_kind="long") is True
    assert state.stage == "decide"
    assert state.advance() is True and state.stage == "inspect"
    assert state.advance() is True and state.stage == "export"
    assert state.advance() is True and state.stage == "done"
    assert state.advance() is True and state.stage is None


@pytest.mark.skipif(importlib.util.find_spec("nicegui") is None, reason="需要可选 web 依赖")
def test_import_and_workbench_guided_flow_runs_end_to_end():
    code = '''
import asyncio
from nicegui import core, ui
from nicegui.events import GenericEventArguments, handle_event
from acceptance_desk import audit
from workbench.app import EXAMPLE_TITLES, import_view, load_example, workbench_view
from workbench.guidance import GUIDE_KEY, WALKTHROUGH_KEY, Guide
from workbench.session import Session

async def check():
    core.loop = asyncio.get_running_loop()
    storage = {}
    guide = Guide(storage)
    session = Session(storage)

    with ui.column():
        import_view(session, lambda *_: None, guide=guide)

    assert GUIDE_KEY not in storage
    welcome_texts = [getattr(e, "content", "") or getattr(e, "text", "") for e in guide.welcome.descendants()]
    assert "关闭" in welcome_texts
    assert "用示例体验（1 分钟）" in welcome_texts

    title, names, texts = load_example("short", "zh-CN")
    assert title == EXAMPLE_TITLES["zh-CN"]["short"]
    session.load(texts["original"], texts["revised"], audit(texts["original"], texts["revised"], mode="rules_only"),
                 title=title, names=names, formats={"original": "txt", "revised": "txt"})

    with ui.column() as wb_root:
        workbench_view(session, lambda: None, guide=guide)

    assert guide.walkthrough.stage == "decide"
    assert guide.walkthrough.sample_kind == "short"

    def click_button(root, label):
        target = next(
            e for e in root.descendants()
            if (getattr(e, "content", None) == label or getattr(e, "text", None) == label)
            and any(ev.type == "click" for ev in e._event_listeners.values())
        )
        listener = next(ev for ev in target._event_listeners.values() if ev.type == "click")
        handle_event(listener.handler, GenericEventArguments(sender=target, client=root.client, args=[]))

    click_button(wb_root, "保留原稿")
    await asyncio.sleep(0)
    assert guide.walkthrough.stage == "inspect"

    click_button(wb_root, "并排对校")
    await asyncio.sleep(0)
    assert guide.walkthrough.stage == "export"

    click_button(wb_root, "预览")
    await asyncio.sleep(0)
    assert guide.walkthrough.stage == "done"
    assert storage[WALKTHROUGH_KEY] == "done"

    strip_texts = [getattr(e, "content", "") or getattr(e, "text", "") for e in guide._strip.descendants()]
    assert "导入我的文稿" in strip_texts

asyncio.run(check())
'''
    subprocess.run([sys.executable, "-c", code], check=True, capture_output=True, text=True)


def test_locale_messages_has_unique_entries_and_covers_new_guidance():
    import ast
    from pathlib import Path

    raw = (Path(__file__).resolve().parents[1] / "workbench" / "assets" / "locale" / "messages.js").read_text(encoding="utf-8")
    body = raw.split("export const messages =", 1)[1].strip().rstrip(";")
    entries = ast.literal_eval(body)
    sources = [row[0] for row in entries]
    assert len(sources) == len(set(sources)), "messages.js contains duplicate source strings"
    for key in (
        "AI 改完稿，先在这里逐处验收",
        "用示例体验（1 分钟）",
        "做出第一个决定",
        "对照检查改动",
        "预览与导出定稿",
        "导入我的文稿",
        "给 AI 的修改意见（可选）",
        "标记说明：",
        "线上讨论与课程成绩（虚构示例）",
        "社区图书馆使用与阅读习惯（虚构示例）",
    ):
        assert key in sources, f"missing translation for {key}"


def test_localized_examples_cover_all_three_languages_and_switch_cleanly():
    from acceptance_desk import audit
    from review_ui import state
    from workbench.app import (
        EXAMPLE_TITLES,
        apply_example_language,
        can_switch_example_language,
        detect_sample,
        load_example,
    )
    from workbench.session import Session

    for lang in ("zh-CN", "zh-TW", "en"):
        for kind, expected_count in (("short", 8), ("long", 13)):
            title, names, texts = load_example(kind, lang)
            assert title == EXAMPLE_TITLES[lang][kind]
            report = audit(texts["original"], texts["revised"], mode="rules_only")
            assert len(report["changes"]) == expected_count
            if lang == "zh-TW":
                assert "髮現" not in texts["revised"]
                assert "系數" not in texts["original"] and "系數" not in texts["revised"]

    sess = Session({})
    title_cn, names_cn, texts_cn = load_example("short", "zh-CN")
    sess.load(
        texts_cn["original"],
        texts_cn["revised"],
        audit(texts_cn["original"], texts_cn["revised"], mode="rules_only"),
        title=title_cn,
        names=names_cn,
        formats={"original": "txt", "revised": "txt"},
    )
    assert detect_sample(sess) == ("zh-CN", "short")
    assert can_switch_example_language(sess) is True

    sess.decide("c001", "rejected")
    sess.display = "compare"
    sess.cur = "c002"
    assert can_switch_example_language(sess) is True

    for target in ("zh-TW", "en", "zh-CN"):
        t, n, tx = load_example("short", target)
        rep = audit(tx["original"], tx["revised"], mode="rules_only")
        apply_example_language(sess, "short", target, rep, t, n, tx)
        assert detect_sample(sess) == (target, "short")
        assert sess.display == "compare"
        assert sess.cur == "c002"
        assert sess.by_id["c001"]["decision"]["status"] == "rejected"
        assert sess.by_id["c001"]["decision"]["final_text"] == sess.by_id["c001"]["original"]["text"]

    state.set_note(sess.review, "c002", "自定义意见")
    assert can_switch_example_language(sess) is False


def test_walkthrough_preserves_stage_on_language_switch():
    storage: dict[str, str] = {}
    wt = WalkthroughState(storage)
    assert wt.enter_workbench(has_changes=True, sample_kind="short") is True
    assert wt.record("decided") is True
    assert wt.stage == "inspect"
    assert wt.enter_workbench(has_changes=True, sample_kind="short", preserve=True) is True
    assert wt.stage == "inspect"


def test_locale_translator_handles_compound_reasons_and_superscripts():
    import shutil
    import subprocess
    from pathlib import Path
    import pytest

    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    root = Path(__file__).resolve().parents[1]
    script = """
import { messages } from "./workbench/assets/locale/messages.js";
const exact = new Map(), patterns = [];
const esc = t => t.replace(/[.*+?^${}()|[\\]\\\\]/g, "\\\\$&");
for (const [s, tw, en] of messages) {
  const tr = { "zh-TW": tw, en };
  if (!s.includes("{")) { exact.set(s, tr); continue; }
  const names = [];
  const pat = s.split(/(\\{\\w+\\})/).map(tok => {
    if (!tok.startsWith("{")) return esc(tok);
    const n = tok.slice(1, -1); names.push(n);
    return n.startsWith("n") ? "([0-9][0-9,]*)" : "(.+?)";
  }).join("");
  patterns.push({ regex: new RegExp("^" + pat + "$", "s"), names, tr });
}
function translate(text, lang, depth = 0) {
  const src = text.trim();
  const d = exact.get(src)?.[lang];
  if (d) return d;
  if (depth === 0 && src.includes("；")) {
    const parts = src.split("；");
    const out = parts.map(p => translate(p, lang, 1));
    if (out.some((p, i) => p !== parts[i])) return out.join(lang === "en" ? "; " : "；");
  }
  for (const { regex, names, tr } of patterns) {
    const m = regex.exec(src);
    if (!m) continue;
    const vals = new Map(names.map((n, i) => [n, m[i + 1]]));
    return tr[lang].replace(/\\{(\\w+)\\}/g, (_, n) => n.startsWith("label") && depth < 3 ? translate(vals.get(n), lang, depth + 1) : vals.get(n));
  }
  return text;
}
const cases = [
  ["1 采", "1 採", "1 A"],
  ["1 留", "1 留", "1 K"],
  ["1 编", "1 編", "1 E"],
  ["原稿 [4]；改稿 (Wang, 2021)", "原稿 [4]；改稿 (Wang, 2021)", "Original [4]; Revision (Wang, 2021)"],
  ["新增引用“(Wang, 2021)”；删去引用“[4]”", "新增引用“(Wang, 2021)”；刪去引用“[4]”", "Added citation “(Wang, 2021)”; Removed citation “[4]”"],
  ["撤销（暂无可用操作） · ⌘Z", "撤銷（暫無可用操作） · ⌘Z", "Undo (Unavailable) · ⌘Z"],
  ["撤销 第 2 处 采用改稿 · ⌘Z", "撤銷 第 2 處 採用改稿 · ⌘Z", "Undo Change 2: Accept revision · ⌘Z"],
  ["请按下列意见只修改对应的句段，其余文字尽量保持不变。", "請按下列意見只修改對應的句段，其餘文字盡量保持不變。", "Edit only the listed passages according to the notes below; keep the rest unchanged."],
  ["请结合全文重新改写结构和表达。作者指定的文本和保留事项应落实到全文，已采用的写法用作参考。", "請結合全文重新改寫結構和表達。作者指定的文本和保留事項應落實到全文，已採用的寫法用作參考。", "Rewrite structure and phrasing across the full text while applying every author instruction and keeping adopted wording as reference."],
];
for (const [src, expTw, expEn] of cases) {
  const gotTw = translate(src, "zh-TW");
  const gotEn = translate(src, "en");
  if (gotTw !== expTw) throw new Error(`TW mismatch for ${src}: ${gotTw} !== ${expTw}`);
  if (gotEn !== expEn) throw new Error(`EN mismatch for ${src}: ${gotEn} !== ${expEn}`);
}
"""
    res = subprocess.run([node, "--input-type=module", "-e", script], cwd=root, capture_output=True, text=True)
    assert res.returncode == 0, res.stderr


def test_native_english_example_flags_first_edit_and_keeps_parity():
    from acceptance_desk import audit
    from workbench.app import load_example

    _, _, zh_texts = load_example("short", "zh-CN")
    _, _, en_texts = load_example("short", "en")
    zh_rep = audit(zh_texts["original"], zh_texts["revised"], mode="rules_only")
    en_rep = audit(en_texts["original"], en_texts["revised"], mode="rules_only")
    assert len(en_rep["changes"]) == len(zh_rep["changes"])
    assert en_rep["changes"][0]["review"]["flagged"] is True
    assert en_rep["summary"]["flagged"] >= 5
