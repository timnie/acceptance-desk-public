"""Import both document versions and recover review progress."""

from __future__ import annotations

import html
from collections.abc import Callable
from pathlib import Path

from nicegui import run, ui
from nicegui.element import Element

from acceptance_desk import ReviewDataError
from review_ui import state

from .controls import appearance_controls, button, disclosure, file_picker, help_icon, open_dialog, tag
from .editing import ProseEditor
from .guidance import WALKTHROUGH_KEY, Guide
from .model_dialogs import ModelDialogs
from .sample_documents import EXAMPLE_TITLES, identify_sample, load_example
from .session import STORE_KEY, Session, audit_documents


def import_view(sess: Session, enter, dark: ui.dark_mode | None = None, *,
                interface_language: Callable[[], str] = lambda: "zh-CN", guide: Guide | None = None,
                models: ModelDialogs | None = None, resume=None,
                saved_title: str | None = None, saved_at: str = "") -> None:
    fields: dict[str, ProseEditor] = {}
    names: dict[str, str | None] = {"original": None, "revised": None}
    format_fields: dict[str, ui.select] = {}
    file_labels: dict[str, ui.label] = {}
    counts: dict[str, ui.label] = {}
    has_text: dict[str, bool] = {"original": False, "revised": False}
    start_button: Element | None = None
    progress_file: bytes | None = None
    loading = False

    def show_error(message: str) -> None:
        error.set_content(html.escape(message))

    def progress_error(message: str) -> None:
        progress_feedback.set_content(html.escape(message))
        if message:
            options_target.run_method("setAttribute", "open", "")

    def show_file_name(label: ui.label, name: str) -> None:
        label.set_text(name)
        label.props["title"] = name
        label.props("translate=no")

    def show_count(side: str, value: str) -> None:
        count = sum(not ch.isspace() for ch in value)
        counts[side].set_text(f"{count:,} 字")
        has_text[side] = count > 0
        if start_button is not None and not start_button.is_deleted:
            if all(has_text.values()):
                start_button.classes(remove="wb-btn-idle")
            else:
                start_button.classes(add="wb-btn-idle")

    async def start(original: str, revised: str, title: str, file_names: dict, formats: dict) -> None:
        nonlocal loading
        if loading:
            return
        saved = progress_file
        missing = "和".join(label for text, label in ((original, "原稿"), (revised, "改稿")) if not text.strip())
        if missing:
            if saved is not None:
                progress_error(f"请先放入保存进度时的{missing}，再恢复审阅。")
            else:
                show_error(f"请先放入{missing}。")
            return
        show_error("")
        progress_error("")
        loading = True
        try:
            existing = sess.storage.get(STORE_KEY)
            existing_title = existing.get("title") if isinstance(existing, dict) else None
            if existing and identify_sample(existing_title) is None and not await confirm_replacement(existing_title):
                return
            note = ui.notification("正在核对进度文件与文稿……" if saved is not None else "正在检查两份文稿……",
                                   spinner=True, timeout=None)
            try:
                report = await run.io_bound(audit_documents, original, revised)
            finally:
                note.dismiss()
        finally:
            loading = False
        if start_button.is_deleted:
            return
        try:
            message = sess.load(original, revised, report, title=title, names=file_names, formats=formats,
                                saved_review=saved)
        except (state.ReviewError, ReviewDataError) as exc:
            if saved is not None:
                progress_error(str(exc))
            else:
                show_error(str(exc))
            return
        sess.rounds = []
        sess.save_enabled = remember.value
        if not sess.save_enabled:
            sess.forget()
        sess.persist()
        enter(message)

    async def confirm_replacement(existing_title: str | None = None) -> bool:
        with ui.dialog().props('aria-label="开始新的审阅"') as dialog, ui.element("div").classes("wb-dialog"):
            tag("h3", "开始新的审阅？")
            if isinstance(existing_title, str) and existing_title.strip():
                tag("p", f"当前本机保存着《{existing_title.strip()}》的审阅进度。开始新审阅会替换这份存档及其历史轮次。")
            else:
                tag("p", "本机已有保存的文稿。开始新审阅会替换这份存档及其历史轮次。"
                         "可以先继续上次审阅，导出需要的记录。")
            with ui.element("div").classes("wb-actions wb-end"):
                button("返回", lambda: dialog.submit(False)).props("data-autofocus")
                button("替换并开始", lambda: dialog.submit(True), "wb-btn primary")
        try:
            return bool(await dialog)
        finally:
            dialog.delete()

    async def on_upload(side: str, event) -> None:
        try:
            text, fmt = state.read_upload(await event.file.read(), event.file.name, "原稿" if side == "original" else "改稿")
        except state.ReviewError as e:
            show_error(str(e))
            return
        fields[side].value = text
        show_count(side, text)
        names[side] = event.file.name
        format_fields[side].value = fmt
        show_file_name(file_labels[side], event.file.name)
        show_error("")

    async def on_progress_upload(event) -> None:
        nonlocal progress_file
        try:
            data = await event.file.read()
            state.parse_progress_file(data)
        except state.ReviewError as exc:
            progress_error(str(exc))
            return
        progress_file = data
        show_file_name(progress_label, event.file.name)
        clear_progress_button.set_visibility(True)
        show_error("")
        progress_error("")
        start_button.set_content("恢复审阅")

    def clear_progress() -> None:
        nonlocal progress_file
        progress_file = None
        show_file_name(progress_label, "")
        clear_progress_button.set_visibility(False)
        progress_error("")
        start_button.set_content("开始检查")

    async def start_typed() -> None:
        original = await fields["original"].settled_value()
        revised = await fields["revised"].settled_value()
        title = Path(names["revised"]).stem if names["revised"] else "粘贴的文稿"
        formats = {side: field.value for side, field in format_fields.items()}
        await start(original, revised, title, dict(names), formats)

    async def start_example(kind: str, *, guided: bool = False) -> None:
        if progress_file is not None:
            progress_error("已选择进度文件。清除后可打开示例，或放入对应文稿来恢复审阅。")
            return
        if guided and guide is not None:
            guide.request_guided_sample()
        title, file_names, texts = load_example(kind, interface_language())
        await start(texts["original"], texts["revised"], title, file_names, dict.fromkeys(texts, "txt"))

    with ui.element("main").classes("wb-import"):
        with ui.element("header").classes("wb-import-head"):
            with ui.element("div").classes("wb-import-title"):
                ui.icon("edit_note").classes("wb-app-icon").props("aria-hidden=true")
                with ui.element("div").classes("wb-import-heading"):
                    tag("h1", "AI 改稿验收台")
                    tag("p", "逐处核对 AI 改稿，由你决定留下哪一句。", "wb-import-subtitle")
            with ui.element("div").classes("wb-import-tools"):
                if sess.beta_model is not None:
                    def import_radar() -> None:
                        with ui.dialog().props('aria-label="审阅雷达"') as dialog, ui.element("div").classes("wb-dialog"):
                            tag("h3", "审阅雷达")
                            tag("p", "项目自训模型已加载。两版稿件准备好后，开始检查即可查看审阅建议。")
                            button("关闭", dialog.close)
                        open_dialog(dialog)
                    button("审阅雷达", import_radar, "wb-btn wb-radar").props("aria-haspopup=dialog")
                if models is not None:
                    button("模型连接", lambda: models.settings(), "wb-btn wb-guide-entry").props("aria-haspopup=dialog")
                if guide is not None:
                    with ui.element("button").classes("wb-btn wb-guide-entry").props(
                            'type=button aria-haspopup=dialog') as guide_button:
                        tag("span", "新手教程")
                    guide_button.on("click", guide.open)
                if dark is not None:
                    appearance_controls(dark)
        if resume is None and sess.storage.get(WALKTHROUGH_KEY) != "done":
            with ui.element("section").classes("wb-flow-strip").props('aria-label="使用步骤"'):
                with ui.element("ol").classes("wb-flow-steps"):
                    for step_num, step_text in (
                        ("1", "放入原稿和 AI 改稿"),
                        ("2", "逐处决定采用或保留"),
                        ("3", "预览并导出定稿"),
                    ):
                        with ui.element("li").classes("wb-flow-step"):
                            tag("span", step_num, "wb-flow-num").props("aria-hidden=true")
                            tag("span", step_text)
                button("用示例体验（1 分钟）", lambda: start_example("short", guided=True), "wb-btn wb-flow-try")
        with ui.element("div").classes("wb-import-formats"):
            with disclosure("PDF 或旧版 .doc 怎么导入？", "wb-conversion"):
                tag("p", "支持直接拖入或选择 .txt、.md 和 Word（.docx）文件。旧版 .doc 请先在 Word 里另存为 .docx。")
                tag("p", "PDF 中能选中的文字可以直接复制，或用微软 MarkItDown 转成 .md 后导入：")
                tag("code", 'markitdown "原稿.pdf" -o "原稿.md"')
                tag("p", "扫描版 PDF 需要先做文字识别。")
                ui.link("打开 MarkItDown 安装与使用说明", "https://github.com/microsoft/markitdown#installation",
                        new_tab=True).classes("wb-link").props("rel=noopener")
        if resume is not None:
            with ui.element("section").classes("wb-resume"):
                with ui.element("div"):
                    sample = identify_sample(saved_title)
                    display_title = EXAMPLE_TITLES["zh-CN"][sample[1]] if sample else (saved_title or "本机保存的文稿")
                    ui.label(display_title).classes("wb-resume-title").props(
                        "translate=no" if saved_title and sample is None else "")
                    if isinstance(saved_at, str) and saved_at:
                        ui.label(f"最近保存 {saved_at}").classes("wb-msg")
                async def resume_click() -> None:
                    nonlocal loading
                    if loading:
                        return
                    loading = True
                    resume_button.props("disabled")
                    try:
                        await resume()
                    finally:
                        loading = False
                        if not resume_button.is_deleted:
                            resume_button.props(remove="disabled")
                resume_button = button("继续上次审阅", resume_click)
        with ui.element("div").classes("wb-cols"):
            for side, zh in (("original", "原稿"), ("revised", "改稿")):
                with ui.element("div").classes("wb-field"):
                    with ui.element("div").classes("wb-field-head"):
                        with ui.element("div").classes("wb-field-title"):
                            ui.icon("description" if side == "original" else "edit_document").props("aria-hidden=true")
                            tag("h2", zh)
                        format_fields[side] = ui.select(state.FORMATS, value="txt").props(
                            f'dense borderless options-dense aria-label="{zh}格式"')
                    fields[side] = ProseEditor(label=zh, on_commit=lambda text, side=side: show_count(side, text)).classes("wb-paste")
                    with ui.element("div").classes("wb-file-row"):
                        file_picker(f"拖入或选择{zh}", ".txt,.md,.markdown,.docx", lambda e, s=side: on_upload(s, e), show_error,
                                    rejected="请选择纯文本、Markdown 或 Word（.docx）文件。PDF 和旧版 .doc 请按上方指引转换。")
                        file_labels[side] = ui.label("").classes("wb-file-name").props("aria-live=polite")
                        counts[side] = ui.label("0 字").classes("wb-file-count")
        error = tag("div", "", "wb-err").props("role=alert")
        with ui.element("div").classes("wb-import-footer"):
            with disclosure("进度与恢复", "wb-import-options") as summary:
                options_target = next(summary.ancestors())
                tag("p", "在工作台用「导出 → 下载进度文件」保存审阅决定。恢复时放入原来的两版文稿，选择该文件，再点「恢复审阅」。")
                with ui.element("div").classes("wb-file-row"):
                    file_picker("选择进度文件（.json）", ".json", on_progress_upload, progress_error,
                                rejected="请选择验收台导出的 .json 进度文件。")
                    progress_label = ui.label().classes("wb-file-name").props("aria-live=polite")
                    clear_progress_button = button("清除", clear_progress, "wb-btn")
                    clear_progress_button.set_visibility(False)
                progress_feedback = tag("div", "", "wb-err").props("role=alert")
                with ui.element("div").classes("wb-help-line"):
                    remember = ui.checkbox("在这台机器保存进度", value=sess.save_enabled)
                    help_icon("本机保存", "勾选后，刷新或用这个浏览器重开时可以继续审阅。换设备时请下载进度文件。")
            with ui.element("div").classes("wb-import-actions"):
                with ui.element("button").classes("wb-btn wb-example-trigger").props(
                        'type=button aria-haspopup=menu'):
                    tag("span", "打开示例")
                    with ui.menu().classes("wb-more-menu").props('anchor="top left" self="bottom left" :offset="[0, 8]"') as ex_menu:
                        for ex_label, ex_kind in (("短文示例", "short"), ("长文示例", "long")):
                            async def pick_example(kind=ex_kind) -> None:
                                ex_menu.close()
                                await start_example(kind)
                            button(ex_label, pick_example, "wb-menu-row")
                start_button = button("开始检查", start_typed, "wb-btn primary wb-btn-idle")
        if guide is not None:
            guide.mount_import(guide_button, try_example=lambda: start_example("short", guided=True))
