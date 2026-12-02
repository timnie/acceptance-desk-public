"""Compose the review page and connect its actions to the current session."""

from __future__ import annotations

import html
from collections.abc import Iterable
from copy import copy
from pathlib import Path

from nicegui import run, ui

from acceptance_desk import MergeError, PendingDecisions, ReviewDataError, original_hints
from acceptance_desk.feedback import SCOPE_LABELS
from review_ui import render, state

from . import view
from .controls import (SearchPicker, appearance_controls, button, dialog_focus, disclosure, file_picker,
                       focus_in, help_icon, menu_action, menu_navigation, menu_toggle, open_dialog, segmented, tag, tip)
from .document_pane import DocumentPane
from .editing import EditorDialog, ProseEditor
from .export_dialogs import show_export, show_preview
from .guidance import Guide
from .keyboard import shortcuts, text_undo
from .model_dialogs import ModelDialogs, article, show_skill_guidance
from .next_round import DEFAULT_REVISION_OPTIONS, LAYOUT_OPTIONS, RevisionRequest
from .sample_documents import detect_sample_kind
from .saving import Autosave
from .session import MODEL_FILTER, Session, audit_documents

FILTER_ZH = {"all": "全部", "pending": "待处理", "flagged": "检查提示", "other": "无提示"}
MODEL_NAME = "审阅雷达"
MODEL_FILTER_ZH = "模型优先"


# Microsoft Fluent System Icons: https://github.com/microsoft/fluentui-system-icons
# MIT license in assets/fluent-LICENSE; the original vectors remain unmodified on disk.
HISTORY_ICONS = {name: (Path(__file__).with_name("assets") / f"arrow-{name}.svg").read_text(encoding="utf-8").replace(
    'fill="#212121"', 'fill="currentColor"').replace('<svg ', '<svg aria-hidden="true" focusable="false" ')
    for name in ("undo", "redo")}


def workbench_view(sess: Session, leave, message: str | None = None, dark: ui.dark_mode | None = None, *,
                   guide: Guide | None = None, models: ModelDialogs | None = None, rerender=None,
                   switch_round=None, viewed_round: int | None = None, preserve_guide: bool = False) -> None:
    review = sess.review
    historical = viewed_round is not None
    round_index = viewed_round if historical else len(sess.rounds)
    filter_labels = dict(FILTER_ZH)
    radar_saturated = sess.radar_saturated
    if sess.reference_suggestions:
        filter_labels[MODEL_FILTER] = "出处待核对"
    elif sess.model_suggestions is not None and not radar_saturated:
        filter_labels[MODEL_FILTER] = MODEL_FILTER_ZH
    if sess.flt not in filter_labels:
        sess.flt = "all"
    saving = Autosave(sess)
    ui.context.client.desktop_autosave = None if historical else saving
    note_editor: ProseEditor | None = None

    async def save_progress() -> None:
        if historical:
            return
        if note_editor is not None:
            await note_editor.settled_value()
        saving.save()
    try:
        is_mac = "Mac" in ui.context.client.request.headers.get("user-agent", "")
    except RuntimeError:  # 无请求的预构造（例如界面检查）使用 Ctrl 标记。
        is_mac = False
    keys = {"undo": "⌘Z" if is_mac else "Ctrl+Z", "redo": "⇧⌘Z" if is_mac else "Ctrl+Y",
            "save": "⌘S" if is_mac else "Ctrl+S"}
    note_sessions: set[str] = set()
    navigation_open = False
    nav_rows: dict[str, ui.html] = {}
    try:        # 原稿存量提示由核心给出；它只是词表命中，不计入进度，算不出来也不影响审阅
        hint_list = original_hints(review, sess.original, sess.revised)
    except ReviewDataError:
        hint_list = []
    hints = view.hints_by_segment(sess.segments, sess.original, hint_list)

    # ------------------------------ 状态变更

    def toggle_navigation(opened: bool) -> None:
        nonlocal navigation_open
        was_open, navigation_open = navigation_open, opened
        main_panel.classes(add="wb-nav-open") if opened else main_panel.classes(remove="wb-nav-open")
        navigation_button.props(f'aria-expanded={str(opened).lower()}')
        if opened:
            focus_in(main_panel, ".wb-search input")
        elif was_open:
            focus_in(shell, ".wb-nav-toggle")

    def select(cid: str | None, *, scroll: bool = False, close_navigation: bool = True,
               changed: tuple[str, ...] | None = None, refilter: bool = False, focus: str = "") -> None:
        if cid is None:
            return
        if close_navigation:
            toggle_navigation(False)
        previous, sess.cur = sess.cur, cid
        repaint = (*(changed or ()), previous, cid)
        document.repaint(repaint)
        if changed is not None:
            refresh_review_controls(repaint)
        else:
            update_navigation(repaint, refilter=refilter)
            side.refresh()
        saving.save()
        if scroll:
            document.scroll_to(cid)
            shell.client.run_javascript(f"""
                setTimeout(() => {{
                    const row = getHtmlElement({navigation.id})?.querySelector('.wb-row[aria-current=true]');
                    if (row?.getClientRects().length) row.scrollIntoView({{block: 'nearest', inline: 'nearest'}});
                }});
            """)
        if focus:
            focus_in(decision_anchor, focus, scroll=True)

    def on_document_select(cid: str, *, scroll: bool = False) -> None:
        select(cid, scroll=scroll)
        if guide is not None:
            guide.notify("inspected", detail="已切换到另一处修改，也可点顶部「并排对校」左右对照两版原文。")

    document = DocumentPane(sess, hints, on_document_select)

    def after_change(ids: list[str]) -> None:
        saving.save()
        document.repaint(ids)
        refresh_review_controls(ids)

    @ui.refreshable
    def pending_map() -> None:
        changes = review["changes"]
        if sess.display == "drafts" or len(changes) < 12:
            return
        bands = {}
        width = max(len(sess.original), len(sess.revised), 1)
        for change in changes:
            if change["decision"]["status"] != "pending":
                continue
            position = change["original"].get("start")
            if position is None:
                position = change["revised"].get("start") or 0
            band = min(19, max(0, position * 20 // width))
            bands.setdefault(band, []).append(change["id"])
        if bands:
            with ui.element("nav").classes("wb-pending-map").props('aria-label="文稿待定修改分布"'):
                for band, ids in bands.items():
                    label = f"定位第 {view.number(ids[0])} 处"
                    if len(ids) > 1:
                        label += f"（附近还有 {len(ids) - 1} 处待定）"
                    button("", lambda cid=ids[0]: reveal(cid),
                           "wb-pending-mark").props(f'aria-label="{label}" title="{label}"').style(f"top:{band * 5}%")

    def refresh_review_controls(ids: Iterable[str | None] | None = None) -> None:
        progress.refresh()
        update_navigation(ids, refilter=True)
        side.refresh()
        history_controls.refresh()
        pending_map.refresh()

    def decide(cid: str, status: str, text: str | None = None) -> None:
        sess.decide(cid, status, text)
        note_sessions.discard(cid)
        nxt = None
        if status != "pending" and sess.auto_advance:
            pending = state.batch_targets(review, sess.visible())
            nxt = state.step(sess.order, pending, cid, +1)
        focus = {"accepted": ".wb-accept", "rejected": ".wb-reject", "pending": ".wb-decision-title"}
        select(nxt or cid, scroll=bool(nxt), changed=(cid,), focus=focus.get(status, ""))
        message = f"第 {view.number(cid)} 处，{view.DECISION_ZH[status]}。"
        if nxt:
            message += f" 已定位到第 {view.number(nxt)} 处。"
        review_feedback.set_text(message)
        if guide is not None and status != "pending":
            guide.notify("decided")

    def undo(direction: str = "undo", *, from_toolbar: bool = False) -> None:
        note_sessions.clear()
        entry = sess.travel(direction)
        if entry is None:
            return
        target = next(iter(entry["decisions"]), None) if len(entry["decisions"]) == 1 else entry["cur"]
        if target and target not in sess.visible():
            clear_filters()
        current = target or sess.cur
        if current is not None:
            select(current, scroll=True, changed=tuple(entry["decisions"]),
                   focus="" if from_toolbar else ".wb-decision-title")
        else:
            after_change(list(entry["decisions"]))
        if from_toolbar:
            opposite = "redo" if direction == "undo" else "undo"
            target_action = direction if (sess.undo if direction == "undo" else sess.redo) else opposite
            focus_in(shell, f".wb-history [data-action={target_action}]:enabled")
        review_feedback.set_text(f"{'已撤销' if direction == 'undo' else '已重做'} {entry['label']}。")

    def save_note(cid: str, value: str) -> None:
        value = (value or "").strip()
        if value == sess.by_id[cid]["decision"]["note"]:
            return
        if cid not in note_sessions:
            sess.record([cid], f"第 {view.number(cid)} 处 修改说明")
            note_sessions.add(cid)
            history_controls.refresh()  # 同一轮文字编辑不会继续改变审阅历史按钮。
        state.set_note(review, cid, value)
        saving.changed()
        if sess.search.strip() or sess.notes_only:
            update_navigation(refilter=True)

    def finish_note(cid: str) -> None:
        note_sessions.discard(cid)
        saving.save()

    def set_filter(name: str, *, scroll: bool = True) -> None:
        sess.flt = name
        vis = sess.visible()
        if sess.cur not in vis and vis:
            select(vis[0], scroll=scroll and not navigation_open, close_navigation=False, refilter=True)
        else:
            update_navigation(refilter=True)
            saving.save()

    def pick_filter(name: str) -> None:
        set_filter(name)
        focus_in(navigation, '.wb-filter [aria-pressed="true"]')

    def pick_row(cid: str) -> None:
        was_open = navigation_open
        select(cid, scroll=True)
        if not was_open:
            focus_in(navigation, '.wb-row[aria-current="true"]')
        if guide is not None:
            guide.notify("inspected", detail="已通过目录定位到另一处修改，也可点顶部「并排对校」左右对照全文。")

    def search_changes(value: str) -> None:
        sess.search = value or ""
        set_filter(sess.flt, scroll=False)

    def filter_notes(value: bool) -> None:
        sess.notes_only = value
        set_filter(sess.flt)

    def step(delta: int, *, focus: str = ".wb-decision-title") -> None:
        select(state.step(sess.order, sess.visible(), sess.cur, delta), scroll=True, focus=focus)
        if guide is not None:
            guide.notify("inspected")

    def batch_dialog(status: str) -> None:
        targets = state.batch_targets(review, sess.visible())
        label = view.DECISION_ZH[status]
        with ui.dialog() as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", f"批量{label}")
            tag("p", f"“{filter_labels[sess.flt]}”里待定的 {len(targets)} 处：{state.describe_ids(targets)}。已决定的不受影响，可整体撤销。"
                if targets else f"“{filter_labels[sess.flt]}”里没有待定的修改。")
            def confirm() -> None:
                done = sess.batch(targets, status)
                after_change(done)
                dialog.close()
            with ui.element("div").classes("wb-actions"):
                confirm_button = button(label, confirm, "wb-btn primary")
                if not targets:
                    confirm_button.props("disabled")
                button("取消", dialog.close)
        open_dialog(dialog, focus_back=(shell, ".wb-menu"))

    def restore_dialog() -> None:
        def show_error(message: str) -> None:
            restore_error.set_content(html.escape(message))

        async def upload(event) -> None:
            nonlocal review
            try:
                message = sess.restore(await event.file.read())
            except (state.ReviewError, ReviewDataError) as exc:
                show_error(str(exc))
                return
            review = sess.review
            note_sessions.clear()
            search_field.value = ""
            notes_filter.value = False
            saving.save()
            desk.refresh()
            refresh_review_controls()
            dialog.close()
            ui.notify(message)

        with ui.dialog() as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", "恢复进度")
            tag("p", "选择用当前两版文稿导出的 .json 文件。成功后会替换当前的审阅决定和修改意见，并清空撤销记录。")
            file_picker("选择进度文件（.json）", ".json", upload, show_error,
                        rejected="请选择验收台导出的 .json 进度文件。")
            restore_error = tag("div", "", "wb-err").props("role=alert")
            button("取消", dialog.close)
        open_dialog(dialog, focus_back=(shell, ".wb-menu"))

    def set_save(enabled: bool) -> None:
        sess.save_enabled = enabled
        saving.save()

    # ------------------------------ 工具栏

    @ui.refreshable
    def progress() -> None:
        p = state.progress(review)
        share = (p["decided"] / p["total"] * 100) if p["total"] else 100
        tag("div", tip(f'<span class="wb-num">已处理 <b>{p["decided"]}</b> / {p["total"]}</span>'
                       f'<span class="wb-track"><i style="width:{share:.0f}%"></i></span>',
                       f'本篇共有 {p["total"]} 处改动，还有 {p["total"] - p["decided"]} 处待处理。'), "wb-prog")

    async def change_document() -> None:
        await save_progress()
        leave()

    def history_dialog(*, from_menu: bool = False) -> None:
        async def open_round(index: int) -> None:
            if switching[0]:
                return
            switching[0] = True
            try:
                await save_progress()
                await switch_round(index)
                if not dialog.is_deleted:
                    dialog.close()
            finally:
                switching[0] = False

        switching = [False]
        with ui.dialog().props('aria-label="审阅轮次"') as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", "审阅轮次")
            with ui.element("div").classes("wb-round-list"):
                for index in range(len(sess.rounds), -1, -1):
                    label = f"第 {index + 1} 轮"
                    if index == round_index:
                        ui.label(f"{label} · 正在查看").classes("wb-msg wb-round-current")
                    else:
                        action = "继续审阅" if index == len(sess.rounds) else "查看"
                        button(f"{action}第 {index + 1} 轮", lambda index=index: open_round(index), "wb-btn wb-round-row")
            with ui.element("div").classes("wb-actions wb-end"):
                button("关闭", dialog.close)
        open_dialog(dialog, focus_back=(shell, ".wb-menu" if from_menu else ".wb-round-button"))

    def sent_dialog() -> None:
        sent = sess.rounds[round_index].get("sent") or {}
        with ui.dialog().props('aria-label="已发送的修改意见"') as dialog, ui.element("div").classes(
                "wb-dialog wb-preview wb-model-preview"):
            tag("h3", "已发送的修改意见")
            ui.label(sent.get("destination", "")).classes("wb-msg")
            params = sent.get("options")
            if isinstance(params, dict):
                scope = SCOPE_LABELS.get(params.get("scope"), "")
                layout = LAYOUT_OPTIONS.get(params.get("layout"), "")
                ui.label(f"第 {round_index + 1} 轮 → 第 {round_index + 2} 轮 · {scope} · {layout}").classes("wb-msg")
                if instructions := params.get("instructions"):
                    with disclosure("当时发送的修订指令", "wb-send-details"):
                        article(instructions)
                if skills := params.get("skills"):
                    show_skill_guidance("当时发送的 Skills", skills)
                elif references := params.get("references"):
                    show_skill_guidance("当时发送的学术修订参考", references)
                for message in params.get("conversation", []):
                    if message.get("role") == "user":
                        with disclosure("当时补充的要求", "wb-send-details"):
                            article(message["content"])
                for execution in params.get("executions", []):
                    ui.label(f"{execution['id']} · {execution['detail']}").classes("wb-msg")
                if overrides := params.get("decision_overrides"):
                    labels = "、".join(f"第 {view.number(cid)} 处" for cid in overrides)
                    ui.label(f"你已确认覆盖{labels}的原有裁决。").classes("wb-msg")
                if params.get("pending"):
                    ui.label(f"待定处以{params.get('baseline', '')}对照，发送时{params.get('pending_inclusion', '')}待定意见。").classes("wb-msg")
                if isinstance(sent.get("created_at"), str):
                    ui.label(sent["created_at"].replace("T", " ", 1)).classes("wb-msg")
            article(sent.get("feedback", ""))
            with ui.element("div").classes("wb-actions wb-end"):
                button("关闭", dialog.close)
        open_dialog(dialog)

    # ------------------------------ 左：修改目录

    @ui.refreshable
    def nav_filters() -> None:
        vis = sess.visible()
        labels = {key: f'{label}<span class="wb-num">{len(vis if key == sess.flt else sess.visible(key))}</span>'
                  for key, label in filter_labels.items()}
        segmented(labels, sess.flt, pick_filter, "wb-seg wb-filter")
        if sess.reference_suggestions:
            tag("div", f"已按两版出处差异筛出 {len(sess.reference_suggestions)} 处待核对。", "wb-filter-status").props("role=status")
        elif radar_saturated:
            tag("div", "逐句模型将本轮改动全部标为待核对。", "wb-filter-status").props("role=status")
        if vis and sess.flt not in ("all", "pending"):
            changes = sess.by_id
            pending = sum(changes[cid]["decision"]["status"] == "pending" for cid in vis)
            tag("div", f"这组还有 {pending} 处待处理" if pending else "这组已处理完", "wb-filter-status").props("role=status")

    def repaint_nav_row(row: ui.html, change: dict) -> None:
        cid = change["id"]
        status = change["decision"]["status"]
        current = cid == sess.cur
        classes = "wb-row" + (" on" if current else "") + (" done" if status != "pending" else "")
        mark = "" if status == "pending" else f'<span class="s">{view.DECISION_ZH.get(status, status)}</span>'
        summary = html.escape(render.short_summary(change))
        row.set_content(f'<span class="n wb-num">{view.number(cid)}</span><span class="t">{summary}</span>{mark}')
        row.classes(replace=classes).props(f'aria-current={str(current).lower()}')

    @ui.refreshable
    def nav_list() -> None:
        vis = sess.visible()
        nav_rows.clear()
        if sess.display == "drafts":
            tag("div", f"{len(vis)} 条逐句记录", "wb-filter-status")
            button("查看逐句记录", lambda: switch_display("compare"))
            return
        with ui.element("div").classes("wb-list"):
            if not vis:
                tag("div", "没有匹配的修改" if sess.search or sess.notes_only else
                    "没有待定的修改" if sess.flt == "pending" else "没有修改", "wb-empty")
            changes = sess.by_id
            for cid in vis:
                row = tag("button").on("click", lambda cid=cid: pick_row(cid))
                nav_rows[cid] = row
                repaint_nav_row(row, changes[cid])
            if hint_list:
                items = "".join(
                    f'<div class="wb-hint"><span class="t">{view.HINT_CATEGORIES[h["category"]]}“{html.escape(h["text"])}”</span>'
                    f'<span class="s">{("第 " + view.number(h["change_id"]) + " 处") if h["change_id"] else ("第 " + str(h["sentence"]["paragraph"] + 1) + " 段")}</span></div>'
                    for h in hint_list)
                tag("details", f'<summary>{tip("原稿已有", "原稿里本来就有、这一轮没有改动的套话和防御表述。只作提示，不计入进度。")}'
                               f'<span class="wb-num">{len(hint_list)}</span></summary>{items}', "wb-disclosure wb-hints", trusted=False)

    def update_navigation(ids: Iterable[str | None] | None = (), *, refilter: bool = False) -> None:
        if refilter:
            vis = sess.visible()
            nav_filters.refresh()
            if ids is None or not vis or list(nav_rows) != vis:
                nav_list.refresh()
                return
        changes = sess.by_id
        for cid in dict.fromkeys(ids or ()):
            if cid in nav_rows:
                repaint_nav_row(nav_rows[cid], changes[cid])

    # ------------------------------ 右：当前修改

    @ui.refreshable
    def side() -> None:
        nonlocal note_editor
        note_editor = None
        if sess.display == "drafts":
            tag("p", "先对照两版全文，再查看逐句记录并作出决定。", "wb-empty")
            return
        c = sess.by_id.get(sess.cur) if sess.cur else None
        if c is None:
            tag("div", "选择一处修改", "wb-empty")
            return
        cid, dec = c["id"], c["decision"]
        status = dec["status"]
        with ui.element("div"):
            with ui.element("div").classes("wb-head"):
                tag("h2", f'第 {view.number(cid)} 处<span class="wb-state {status}">{view.DECISION_ZH.get(status, status)}</span>', "wb-decision-title").props("tabindex=-1")
                with ui.element("div").classes("wb-pager"):
                    tag("button", "‹", "wb-icon").props("data-wb-step=previous aria-label=上一处 title=上一处").on("click", lambda: step(-1, focus='[data-wb-step=previous]'))
                    tag("button", "›", "wb-icon").props("data-wb-step=next aria-label=下一处 title=下一处").on("click", lambda: step(+1, focus='[data-wb-step=next]'))
            tag("span", "", "wb-mobile-save").bind_content_from(saving, "message")
            natures = view.nature(c)
            k = render.edit_count(c)
            if natures or k > 1:
                with ui.element("div").classes("wb-tags"):
                    for label, tone in natures:
                        tag("span", label, "wb-tag" + (" warn" if tone == "warn" else ""))
                    if k > 1:
                        tag("span", tip(f"{k} 处字词变化", "这一处里有多处字词变化，只能整处采用或保留；要逐词取舍请用“自行编辑”。"), "wb-tag")
        ev = render.evidence(c)
        effect = view.likely_purpose(c)
        tag("div", render.card_pair_html(c), "wb-pair wb-serif", trusted=False)
        rows = []
        if cid in sess.reference_suggestions:
            evidence = "；".join(f"{'原稿' if side == 'original' else '改稿'} {text}"
                                 for side, text in sess.reference_suggestions[cid])
            rows.append(("出处待核对", html.escape(evidence)))
        if not radar_saturated and sess.model_suggestions is not None and cid in sess.model_suggestions:
            rows.append((MODEL_NAME, "建议优先审阅这处修改"))
        if ev["rules"]:
            rows.append((tip("检查依据", "词表规则的命中，不是语义判断。"), html.escape("；".join(ev["rules"]))))
        if ev["model"]:
            rows.append((tip("模型提示", "语义模型的判断，可能有误。"), html.escape("；".join(ev["model"]))))
        if rows:
            tag("div", "".join(f'<span class="k">{key}</span><span>{value}</span>' for key, value in rows), "wb-dl", trusted=False)
        with disclosure("改动细节", "wb-change-details"):
            tag("h3", "文字变化")
            with ui.element("ul"):
                for item in ev["observed"]:
                    tag("li", html.escape(item), trusted=False)
            if effect:
                tag("h3", "可能产生的影响")
                tag("p", html.escape(effect[0]), trusted=False)
        if historical:
            if dec["note"]:
                tag("h3", "修改意见", "wb-msg")
                tag("p", html.escape(dec["note"]), "wb-archived-note").props("translate=no")
            if cid in sess.drafts:
                tag("h3", "未提交的编辑草稿", "wb-msg")
                tag("p", html.escape(sess.drafts[cid]), "wb-archived-note").props("translate=no")
            return
        with ui.element("div").classes("wb-decide"):
            for choice, label, control in (("accepted", "采用改稿", "wb-accept"), ("rejected", "保留原稿", "wb-reject")):
                pressed = status == choice
                hotkey = "A" if choice == "accepted" else "R"
                button(label, lambda choice=choice: decide(cid, choice),
                       f"wb-btn tall {control}" + (" on" if pressed else "")).props(
                    f'aria-pressed={str(pressed).lower()} title="{label}（Alt+Shift+{hotkey}）" aria-keyshortcuts="Alt+Shift+{hotkey}"')
        with ui.element("div").classes("wb-minor"):
            tag("button", "自行编辑", "wb-link wb-edit-trigger").on("click", lambda: edit_dialog(c))
            tag("button", "稍后处理", "wb-link wb-defer").on("click", lambda: step(+1, focus=".wb-defer"))
            if status != "pending":
                tag("button", "改回待定", "wb-link").on("click", lambda: decide(cid, "pending"))
        with ui.element("div").classes("wb-fb"):
            with ui.element("div").classes("wb-help-line"):
                tag("span", "修改意见", "wb-msg")
                help_icon("修改意见", "像聊天一样写清要改什么、怎么改。生成新稿时全部自动发送，优先于之前的采用、保留原稿和自行编辑。")
            area = ProseEditor(dec["note"], label="修改意见", on_commit=lambda value: save_note(cid, value)).classes("wb-note-editor")
            note_editor = area

            async def note_blurred() -> None:
                await area.settled_value()
                finish_note(cid)

            area.on("focusout", note_blurred, [])
            button("交给模型修改", lambda: open_generation(), "wb-btn wb-note-send")
        if cid in sess.drafts:
            button("继续编辑草稿", lambda: edit_dialog(c, from_draft=True), "wb-link wb-draft-trigger")

    def edit_dialog(c: dict, *, from_draft: bool = False) -> None:
        cid, dec = c["id"], c["decision"]
        committed = dec["final_text"] if dec["status"] == "edited" else (c["revised"]["text"] or c["original"]["text"])
        start = sess.drafts.get(cid, committed)
        discarded = False

        def draft_changed(value: str) -> None:
            sess.drafts[cid] = value or ""
            saving.changed()

        with EditorDialog() as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", f"自行编辑第 {view.number(cid)} 处")
            tag("div", "保存后用于终稿；关闭后保留草稿。留空保存会删去这一句。", "wb-msg")
            area = ProseEditor(start, label="自行编辑", on_commit=draft_changed).classes("wb-draft-editor")

            async def save() -> None:
                if area.gate.composing:
                    return
                decide(cid, "edited", await area.settled_value())
                dialog.close()

            def discard() -> None:
                nonlocal discarded
                discarded = True
                sess.drafts.pop(cid, None)
                saving.save()
                dialog.close()
                side.refresh()

            shortcuts(dialog, save=save)
            focused = False

            def focus_editor(event) -> None:
                nonlocal focused
                if not focused and event.args["width"] > 0 and event.args["height"] > 0:
                    focused = True
                    dialog.run_method("focus", ".cm-content")

            area.on("geometry-change", focus_editor)

            async def closed() -> None:
                if not discarded:
                    await area.settled_value()
                saving.save()
                side.refresh()
                trigger = ".wb-draft-trigger" if from_draft and cid in sess.drafts else ".wb-edit-trigger"
                focus_in(decision_anchor, trigger, scroll=True)

            dialog.on("hide", closed)
            with ui.element("div").classes("wb-actions"):
                button("保存", save, "wb-btn primary").props("title=保存（⌘/Ctrl+S）")
                button("关闭", dialog.close)
                button("放弃草稿", discard, "wb-link")
        dialog.open()

    # ------------------------------ 导出

    async def export_dialog() -> None:
        if guide is not None:
            guide.notify("exported")
        await save_progress()
        dialog = show_export(sess, review, generate=open_generation if models is not None else None)
        dialog_focus(dialog, shell, ".wb-export")

    generation_dialog = None
    opening_generation = False

    async def open_generation(choice: dict | None = None, *, close_export=None) -> None:
        nonlocal generation_dialog, opening_generation
        if opening_generation or (generation_dialog is not None and not generation_dialog.is_deleted):
            return
        if guide is not None:
            guide.notify("exported")
        opening_generation = True
        try:
            await save_progress()
            if shell.is_deleted:
                return
            options = dict(DEFAULT_REVISION_OPTIONS) if choice is None else choice

            async def prepare(selected: dict) -> RevisionRequest:
                snapshot = copy(sess)
                snapshot.review = state.new_review(sess.review)
                snapshot.formats = dict(sess.formats)
                snapshot.drafts = dict(sess.drafts)
                return await run.io_bound(RevisionRequest.prepare, snapshot, dict(selected))

            def matches(request: RevisionRequest) -> bool:
                return not shell.is_deleted and request.matches(sess)

            request = await prepare(options)
            if shell.is_deleted:
                return
            if not matches(request):
                ui.notify("审阅内容已变化。请重新打开「生成新稿」。", type="warning")
                return
            with shell:
                generation_dialog = models.revision(
                    request, options=options, prepare=prepare,
                    matches=matches,
                    advance=create_round,
                    filename=f"{sess.title}_第{round_index + 2}轮候选稿.{sess.formats.get('revised', 'txt')}",
                )
            dialog_focus(generation_dialog, shell, ".wb-export" if close_export else ".wb-generate")
            if close_export is not None:
                close_export()
        except (PendingDecisions, MergeError, ReviewDataError) as exc:
            ui.notify(str(exc), type="negative")
        finally:
            opening_generation = False

    async def create_round(request: RevisionRequest, candidate: str, destination: str,
                           decision_overrides: tuple[str, ...]) -> None:
        await save_progress()
        report = await run.io_bound(audit_documents, request.baseline, candidate)
        if shell.is_deleted or not request.matches(sess):
            raise ValueError("审阅内容已变化。请按当前决定重新生成，或下载这份候选稿。")
        sess.advance(request.baseline, candidate, report, feedback=request.feedback, destination=destination,
                     revision_options={"scope": request.scope, "layout": request.layout, "pending": request.pending,
                                       "pending_inclusion": request.pending_inclusion, "baseline": request.pending_version,
                                       "instructions": request.instructions,
                                       **({"skills": request.skill_guidance} if request.skills else {}),
                                       "conversation": [{"role": role, "content": text} for role, text in request.conversation],
                                       "executions": [entry.payload for entry in request.execution_log],
                                       "decision_overrides": list(decision_overrides)})
        rerender(f"已开启第 {len(sess.rounds) + 1} 轮验收。")

    desk = ui.refreshable(document.render)

    # ------------------------------ 布局

    def clear_filters() -> None:
        sess.flt, sess.search, sess.notes_only = "all", "", False
        search_field.value = ""
        notes_filter.value = False

    def reveal(cid: str) -> None:
        if sess.display == "drafts":
            switch_display("compare")
        refilter = cid not in sess.visible()
        if refilter:
            clear_filters()
        select(cid, scroll=True, refilter=refilter, focus=".wb-decision-title")

    def quick_jump() -> None:
        ids = {change["id"]: f'第 {view.number(change["id"])} 处 · {render.short_summary(change)}'
               for change in review["changes"]}
        if not ids:
            return

        selection = None

        def picked(cid: str) -> None:
            nonlocal selection
            selection = cid
            dialog.close()

        def closed() -> None:
            dialog.delete()
            if selection is not None:
                reveal(selection)
            else:
                focus_in(shell, ".wb-menu")

        with ui.dialog().props('aria-label="定位修改"') as dialog, ui.element("section").classes("wb-dialog") as body:
            tag("h3", "定位修改")
            picker = SearchPicker(ids, sess.cur or next(iter(ids)), "修改编号或摘要", picked)
            button("取消", dialog.close)
        dialog.on("show", lambda: focus_in(body, ".wb-picker input"), [])
        dialog.on("hide", closed, [])
        picker.props("open")
        dialog.open()

    def preview_dialog() -> None:
        if guide is not None:
            guide.notify("exported")
        saving.save()
        dialog = show_preview(sess, review)
        dialog_focus(dialog, shell, ".wb-preview-trigger")

    @ui.refreshable
    def history_controls() -> None:
        with ui.element("div").classes("wb-history").props('role=group aria-label="编辑历史"'):
            for direction, label, stack, shortcut in (
                ("undo", "撤销", sess.undo, "Meta+Z Control+Z"),
                ("redo", "重做", sess.redo, "Meta+Shift+Z Control+Y Control+Shift+Z"),
            ):
                detail = f' {stack[-1]["label"]}' if stack else "（暂无可用操作）"
                title = html.escape(f"{label}{detail} · {keys[direction]}", quote=True)
                control = tag("button", HISTORY_ICONS[direction], "wb-icon wb-undo").props(
                    f'aria-label="{label}" title="{title}" aria-keyshortcuts="{shortcut}" data-action={direction}').on(
                        "click", lambda direction=direction: undo(direction, from_toolbar=True))
                if not stack:
                    control.props("disabled")

    @ui.refreshable
    def display_switch() -> None:
        displays = {"proof": "连续正文", "compare": "并排对校"}
        if sess.unpaired_rewrite:
            displays = {"drafts": "全文对照", **displays}
        segmented(displays, sess.display, switch_display)
        button("预览", preview_dialog, "wb-btn wb-toolbar-action wb-preview-trigger").props(
            'title="预览按当前决定合并后的完整文稿"')
        help_icon("修订标记", "下划线表示新增，删除线表示删去；两者相邻表示替换。排版变化单独提示。")
        if not historical:
            history_controls()

    def switch_display(value: str) -> None:
        changes_review_controls = "drafts" in (sess.display, value)
        sess.display = value
        desk.refresh()
        if changes_review_controls:
            update_navigation(None, refilter=True)
            side.refresh()
        pending_map.refresh()
        saving.save()
        display_switch.refresh()
        if guide is not None:
            guide.notify("inspected")

    def radar_summary() -> str:
        total = len(sess.order)
        hits = len(sess.model_suggestions or ())
        detail = f"本轮 {total} 条记录，{hits} 条超过冻结阈值。"
        if sess.reference_suggestions:
            detail += f" 逐句模型全部命中，已用两版出处差异筛出 {len(sess.reference_suggestions)} 处。"
        elif radar_saturated:
            detail += " 逐句模型全部命中，当前没有出处差异可用于缩小范围。"
        return f"项目自训的 run03 分类器，在本机导入两版文稿时自动运行。{detail} 生成模型在「模型连接」中单独选择。"

    def radar_details() -> None:
        with ui.dialog().props('aria-label="审阅雷达"') as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", "审阅雷达")
            ui.label(radar_summary()).classes("wb-msg")
            button("关闭", dialog.close)
        open_dialog(dialog, focus_back=(shell, ".wb-radar"))

    def rename_document() -> None:
        def confirm() -> None:
            title = title_field.value.strip()
            if not title:
                title_field.error = "请输入文稿名称"
                return
            if any(character in '/\\' or ord(character) < 32 for character in title):
                title_field.error = "名称不能含斜杠或控制字符"
                return
            sess.title = title
            title_button.set_content(html.escape(title))
            saving.save()
            dialog.close()

        with ui.dialog().props('aria-label="重命名文稿"') as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", "重命名文稿")
            title_field = ui.input("文稿名称", value=sess.title).props("outlined maxlength=120 data-autofocus")
            title_field.on("keydown.enter", confirm, [])
            with ui.element("div").classes("wb-actions wb-end"):
                button("取消", dialog.close)
                button("保存", confirm, "wb-btn primary")
        open_dialog(dialog, focus_back=(shell, ".wb-doc-rename"))

    def toggle_auto(value: bool) -> None:
        sess.auto_advance = value

    versions = html.escape(f'{sess.names.get("original") or "原稿"} → {sess.names.get("revised") or "改稿"}')
    with ui.element("div").classes("wb-shell").props("tabindex=-1 autofocus") as shell:
        for modifier in ("ctrl", "meta"):
            shell.on(f"keydown.{modifier}.k.exact.prevent.stop", quick_jump, [])
        if not historical:
            def decide_by_key(event) -> None:
                if sess.display != "drafts" and sess.cur is not None:
                    decide(sess.cur, "accepted" if event.args == "KeyA" else "rejected")
            shell.on("keydown", decide_by_key, js_handler="""(event) => {
                if (event.defaultPrevented || event.repeat || event.isComposing ||
                    !event.altKey || !event.shiftKey || event.metaKey || event.ctrlKey ||
                    !['KeyA', 'KeyR'].includes(event.code) ||
                    event.target.closest('input, textarea, select, [contenteditable=true], [role=dialog], [role=menu]')) return;
                event.preventDefault();
                emit(event.code);
            }""")
            shortcuts(shell, save=save_progress, undo=undo, redo=lambda: undo("redo"),
                      previous=lambda: step(-1), next_change=lambda: step(1))
        with ui.element("header").classes("wb-bar wb-bar-generation" if models is not None else "wb-bar"):
            with ui.element("div").classes("wb-bar-side") as document_anchor:
                navigation_button = ui.button(icon="format_list_bulleted", color=None,
                                              on_click=lambda: toggle_navigation(True)).props(
                    'flat dense round aria-label="修改目录" aria-expanded=false').classes("wb-nav-toggle")
                ui.icon("description").classes("wb-doc-icon").props("aria-hidden=true")
                with ui.element("div").classes("wb-document"):
                    if historical:
                        tag("div", tip(html.escape(sess.title), versions), "wb-doc", trusted=False).props("translate=no")
                    else:
                        title_button = button(sess.title, rename_document, "wb-doc wb-doc-rename").props(
                            'type=button aria-haspopup=dialog translate=no')
                        title_button.tooltip("点击重命名文稿")
                    with ui.element("div").classes("wb-document-meta"):
                        if sess.rounds and switch_round is not None:
                            button(f"第 {round_index + 1} 轮", history_dialog, "wb-link wb-round-button").props(
                                'aria-haspopup=dialog aria-label="切换审阅轮次"')
                            if historical:
                                tag("span", "历史", "wb-mode")
                        else:
                            tag("span", "验收台", "wb-brand")
                        if sess.model_suggestions is not None:
                            tag("span", MODEL_NAME, "wb-mode")
                            button("?", radar_details, "wb-help wb-radar").props(
                                'type=button aria-label="审阅雷达说明" aria-haspopup=dialog')
            with ui.element("div").classes("wb-view-controls") as view_controls_anchor:
                display_switch()
            with ui.element("div").classes("wb-bar-side end") as export_actions:
                if not historical:
                    button("", save_progress, "wb-save-status").bind_content_from(saving, "message").props(
                        'aria-label="保存进度" title="保存进度（⌘/Ctrl+S）"')
                progress()
                export_class = "wb-btn wb-toolbar-action" if models is not None else "wb-btn wb-toolbar-action primary"
                export_button = button("导出", export_dialog, export_class + " wb-export").props(
                    'aria-haspopup=dialog title="导出合并后的文稿、修改意见、审阅记录或进度文件"')
                if models is not None:
                    generate_button = button("生成新稿", open_generation,
                                             "wb-btn wb-toolbar-action primary wb-generate").props(
                        'aria-haspopup=dialog title="连接模型并按审阅意见生成新稿"')
                if dark is not None:
                    appearance_controls(dark)
                with ui.button(icon="more_horiz", color=None).props("flat dense aria-label=更多").classes("wb-menu") as more_button:
                    with ui.menu().classes("wb-more-menu").props('role=menu aria-label="更多操作" transition-show=fade transition-hide=fade') as more_menu:
                        if historical:
                            menu_items = [menu_action("查看已发送的修改意见…", sent_dialog),
                                          menu_action("审阅轮次…", lambda: history_dialog(from_menu=True)),
                                          menu_action("返回当前轮…", lambda: switch_round(len(sess.rounds)))]
                        else:
                            menu_items = [menu_action("保存进度", save_progress, keys["save"])]
                            menu_items.append(menu_action("定位修改…", quick_jump, "⌘/Ctrl+K"))
                            if models is not None:
                                menu_items.append(menu_action("模型连接…", lambda: models.settings(
                                    focus_back=(shell, ".wb-menu"),
                                    local_review=radar_summary() if sess.model_suggestions is not None else "")))
                            if sess.rounds:
                                menu_items.append(menu_action("审阅轮次…", lambda: history_dialog(from_menu=True)))
                            ui.separator()
                            menu_items.append(menu_action("批量采用改稿…", lambda: batch_dialog("accepted")))
                            menu_items.append(menu_action("批量保留原稿…", lambda: batch_dialog("rejected")))
                            ui.separator()
                            menu_items.append(menu_action("恢复进度…", restore_dialog))
                            menu_items.append(menu_action("更换文稿…", change_document))
                            ui.separator()
                            menu_items.append(menu_toggle("决定后自动前进", sess.auto_advance, toggle_auto))
                            menu_items.append(menu_toggle("在本机保存进度", sess.save_enabled, set_save))
                            if guide is not None:
                                ui.separator()
                                menu_items.append(menu_action("新手教程…", guide.restart_walkthrough))
                        menu_navigation(more_menu, menu_items)
        review_feedback = ui.label("").classes("wb-sr-only").props("role=status aria-live=polite")
        walkthrough_strip = ui.element("section").classes("wb-walkthrough").props('aria-label="三步上手引导"')
        walkthrough_strip.set_visibility(False)
        with ui.element("main").classes("wb-main") as main_panel:
            button("", lambda: toggle_navigation(False), "wb-nav-backdrop").props('tabindex=-1 aria-hidden=true')
            with ui.element("nav").classes("wb-nav") as navigation:
                navigation.props('aria-label="修改目录"')
                navigation_button.props(f"aria-controls=ng-{navigation.id}")
                navigation.on("keydown.esc.prevent.stop", lambda: toggle_navigation(False))
                navigation.on("keydown.tab", js_handler="""(event) => {
                    const nav = event.currentTarget;
                    if (!nav.closest('.wb-nav-open') || !matchMedia('(max-width: 900px)').matches) return;
                    const controls = [...nav.querySelectorAll('button, input, summary, [tabindex="0"]')]
                        .filter(el => el.tabIndex >= 0 && !el.disabled && el.getClientRects().length);
                    const bound = event.shiftKey ? controls[0] : controls.at(-1);
                    if (event.target === bound) {
                        event.preventDefault();
                        (event.shiftKey ? controls.at(-1) : controls[0])?.focus();
                    }
                }""")
                with ui.element("div").classes("wb-nav-head"):
                    with ui.element("div").classes("wb-help-line"):
                        tag("span", "修改目录")
                        filters_help = "各数字是当前匹配的处数。「待处理」只看未决定的修改。「检查提示」按检查发现筛选，「无提示」显示其余修改。"
                        if sess.reference_suggestions:
                            filters_help += "「出处待核对」显示在另一版全文中找不到相同标记的出处。"
                        elif MODEL_FILTER in filter_labels:
                            filters_help += "「模型优先」按审阅雷达的推荐筛选，可与「检查提示」重叠。"
                        help_icon("目录筛选", filters_help)
                    ui.button(icon="close", color=None, on_click=lambda: toggle_navigation(False)).props(
                        'flat dense round aria-label="关闭目录"')
                search_field = ui.input(value=sess.search, placeholder="查找修改与意见",
                                        on_change=lambda e: search_changes(e.value)).props("outlined dense clearable debounce=250").classes("wb-search")
                with search_field.add_slot("prepend"):
                    ui.icon("search").props("aria-hidden=true")
                text_undo(search_field)
                notes_filter = ui.checkbox("有修改意见", value=sess.notes_only,
                                           on_change=lambda e: filter_notes(e.value)).props("dense").classes("wb-notes-filter").tooltip(
                                               "仅显示填写了文字意见的修改")
                if sess.model_error:
                    tag("div", html.escape(f"模型优先筛选暂不可用。{sess.model_error}"), "wb-msg")
                nav_filters()
                nav_list()
            with ui.element("div").classes("wb-reader"):
                desk()
                pending_map()
            with ui.element("aside").classes("wb-side") as decision_anchor:
                side()
        if guide is not None:
            guide.mount_workbench(
                shell,
                walkthrough_strip,
                targets={
                    "decide": (decision_anchor,),
                    "inspect": (view_controls_anchor, navigation),
                    "export": (export_actions,),
                },
                has_changes=bool(review["changes"]),
                sample_kind=detect_sample_kind(sess),
                change_document=change_document,
                preserve=preserve_guide,
            )

        def locate_initial_change() -> None:
            shell.client.run_javascript(f"""
                if (document.activeElement === document.body) getHtmlElement({shell.id})?.focus({{preventScroll: true}});
            """)
            document.scroll_to(sess.cur)

        ui.timer(0.1, locate_initial_change, once=True)
    if not historical:
        saving.save()
    if message:
        ui.notify(message, timeout=6000)
