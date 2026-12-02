"""供工作台各个面板共用的原生控件。"""

import html
import json
from contextlib import contextmanager

from nicegui import ui


def tag(name: str, content: str = "", classes: str = "", *, trusted: bool = True):
    """一个原生标签。content 必须已转义；trusted=False 时再经浏览器端消毒（用于含用户文稿的片段）。"""
    return ui.html(content, tag=name, sanitize=not trusted).classes(classes)


def button(text: str, on_click, classes: str = "wb-btn"):
    return tag("button", html.escape(text), classes).on("click", on_click)


def segmented(options: dict, current, on_pick, classes: str = "wb-seg", *, label: str = "") -> None:
    """分段控件：一组互斥的选项，当前项高亮。options 是 {值: 文字}。"""
    buttons = {}

    def select(value) -> None:
        for key, item in buttons.items():
            if key == value:
                item.classes(add="on")
            else:
                item.classes(remove="on")
            item.props(f'aria-pressed={str(key == value).lower()}')
        on_pick(value)

    with ui.element("div").classes(classes).props("role=group") as group:
        if label:
            group.props["aria-label"] = label
        for value, text in options.items():
            buttons[value] = tag("button", text, "on" if value == current else "").props(
                f'aria-pressed={str(value == current).lower()}').on("click", lambda value=value: select(value))


@contextmanager
def disclosure(label: str, classes: str = ""):
    """原生展开控件负责键盘操作、展开状态与读屏反馈。"""
    with ui.element("details").classes(f"wb-disclosure {classes}"):
        summary = tag("summary", html.escape(label))
        with ui.element("div").classes("wb-disclosure-body"):
            yield summary


def file_picker(label: str, accept: str, on_upload, on_error, *, rejected: str) -> None:
    """整颗按钮都能打开文件选择器；已读入的文件名由调用处显示。"""
    upload = ui.upload(on_upload=on_upload, auto_upload=True, max_files=1,
                       on_rejected=lambda: on_error(rejected))
    upload.props(f"flat accept={accept}").classes("wb-file-picker")
    upload.add_slot("header", f'''
        <q-btn v-if="props.isUploading" flat no-caps class="wb-file-button"
            label="取消上传" @click="props.abort" />
        <q-btn v-else flat no-caps class="wb-file-button" icon="attach_file"
            label="{label}" @click="props.pickFiles">
            <q-uploader-add-trigger />
        </q-btn>
    ''')
    upload.add_slot("list", '<template></template>')
    upload.on("dragenter", js_handler="e => e.currentTarget.classList.add('wb-drag-over')")
    upload.on("dragleave", js_handler="e => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.classList.remove('wb-drag-over') }")
    upload.on("drop", js_handler="e => e.currentTarget.classList.remove('wb-drag-over')")
    upload.on("finish", upload.reset, [])
    upload.on("failed", lambda: on_error(f"{label}时上传失败，请重试。"), [])


def help_icon(label: str, description: str) -> None:
    with ui.element("button").classes("wb-help").props(f'type=button aria-label="{label}说明"') as control:
        tag("span", "?").props("aria-hidden=true")
        tooltip = ui.tooltip(description).classes("wb-help-tooltip").props(
            'anchor="bottom middle" self="top middle" :offset="[0,6]" transition-show=fade transition-hide=fade :delay=180')
    control.on("click", lambda: tooltip.run_method("show"))


def focus_in(container, selector: str, *, scroll: bool = False) -> None:
    """在刷新后的 DOM 中定位控件。"""
    if container.is_deleted:
        return
    container.client.run_javascript(f"""
        setTimeout(() => {{
            const control = getHtmlElement({container.id})?.querySelector({json.dumps(selector)});
            if (!control?.getClientRects().length || control.disabled) return;
            control.focus({{preventScroll: true}});
            if ({str(scroll).lower()}) control.scrollIntoView({{block: 'nearest', inline: 'nearest'}});
        }});
    """)


def dialog_focus(dialog, container, selector: str) -> None:
    """关闭后把焦点还给打开弹窗的控件，即使控件已经重绘。"""
    dialog.on("hide", lambda: focus_in(container, selector), [])


def open_dialog(dialog, *, focus_back=None):
    """Open a disposable dialog and optionally restore focus when it closes."""
    if focus_back is not None:
        dialog_focus(dialog, *focus_back)
    dialog.on("hide", dialog.delete, [])
    dialog.open()
    return dialog


class SearchPicker(ui.element):
    """在所属面板内显示搜索结果，使用原生按钮完成选择。"""

    def __init__(self, options: dict, value: str, label: str, on_pick=None) -> None:
        super().__init__("details")
        self.options, self.value = options, value
        self.label = label
        self.on_pick = on_pick
        self.classes("wb-picker")
        with self:
            self.summary = tag("summary", self._title())
            self.search = ui.input(f"搜索{label}", on_change=lambda: self.rows.refresh()).props(
                "dense outlined clearable").classes("w-full")
            with ui.element("div").classes("wb-picker-results").props(f'aria-label="{label}"'):
                self.rows()

    def _title(self) -> str:
        current = html.escape(self.options.get(self.value, self.value))
        return f'<span>{html.escape(self.label)}</span><strong>{current}</strong>'

    @ui.refreshable_method
    def rows(self) -> None:
        query = (self.search.value or "").casefold().strip()
        matches = [(key, text) for key, text in self.options.items()
                   if query in key.casefold() or query in text.casefold()]
        for key, text in matches[:120]:
            button(text, lambda key=key: self._pick(key), "wb-picker-option").props(
                f'aria-pressed={str(self.value == key).lower()}')
        if not matches:
            tag("p", "没有匹配项", "wb-msg")
        if len(matches) > 120:
            tag("p", "输入更多字符以缩小范围", "wb-msg")

    def _pick(self, value: str) -> None:
        self.set_options(self.options, value=value)
        self.run_method("removeAttribute", "open")
        self.client.run_javascript(f"getHtmlElement({self.summary.id})?.focus()")
        if self.on_pick:
            self.on_pick(value)

    def set_options(self, options: dict, *, value: str) -> None:
        self.options, self.value = options, value
        self.summary.set_content(self._title())
        self.rows.refresh()

    def disable(self) -> None:
        self.props("inert")

    def enable(self) -> None:
        self.props(remove="inert")


APPEARANCES = {"system": None, "light": False, "dark": True}
INTERFACE_LANGUAGES = (("zh-CN", "简", "简体中文"), ("zh-TW", "繁", "繁體中文"), ("en", "EN", "English"))


def menu_action(label: str, on_click, shortcut: str = ""):
    with ui.element("button").classes("wb-menu-row").props("type=button role=menuitem") as item:
        tag("span", "", "wb-menu-check").props("aria-hidden=true")
        tag("span", html.escape(label), "wb-menu-label")
        if shortcut:
            tag("kbd", html.escape(shortcut), "wb-menu-key")
    item.on("click", on_click)
    menu = next(parent for parent in item.ancestors() if isinstance(parent, ui.menu))
    item.on("click", menu.close)
    return item


def menu_toggle(label: str, value: bool, on_change):
    """整行可点击的菜单开关；小勾选标记与读屏状态同时更新。"""
    with ui.element("button").classes("wb-menu-row").props(
            f'type=button role=menuitemcheckbox aria-checked={str(value).lower()}') as item:
        mark = tag("span", "✓" if value else "", "wb-menu-check").props("aria-hidden=true")
        tag("span", html.escape(label), "wb-menu-label")

    def toggle() -> None:
        nonlocal value
        value = not value
        mark.set_content("✓" if value else "")
        item.props(f'aria-checked={str(value).lower()}')
        on_change(value)

    item.on("click", toggle)
    return item


def menu_navigation(menu, items: list) -> None:
    """使用原生按钮保留 Enter/空格激活，补齐菜单方向键与首尾跳转。"""
    current = -1

    def remember(index: int) -> None:
        nonlocal current
        current = index

    def focus(index: int) -> None:
        remember(index % len(items))
        items[current].run_method("focus")

    menu.on("show", lambda: remember(-1))
    for index, item in enumerate(items):
        item.on("focus", lambda index=index: remember(index))
    menu.on("keydown.down.prevent.stop", lambda: focus(current + 1))
    menu.on("keydown.up.prevent.stop", lambda: focus(current - 1 if current >= 0 else -1))
    menu.on("keydown.home.prevent.stop", lambda: focus(0))
    menu.on("keydown.end.prevent.stop", lambda: focus(-1))


def appearance_menu(dark: ui.dark_mode):
    """外观独立于文稿进度，自动模式由框架跟随系统。"""
    with ui.button(icon="contrast", color=None).props("flat dense aria-label=外观").classes("wb-appearance"):
        with ui.menu().classes("wb-appearance-menu").props("transition-show=fade transition-hide=fade"):
            tag("div", "外观", "wb-menu-title")
            return ui.radio({"system": "跟随系统", "light": "浅色", "dark": "深色"}).props("dense size=xs").bind_value(
                dark, forward=lambda value: APPEARANCES[value],
                backward=lambda value: next(key for key, mode in APPEARANCES.items() if mode is value))


def appearance_controls(dark: ui.dark_mode) -> None:
    with ui.element("div").classes("wb-appearance-controls"):
        appearance_menu(dark)
        with ui.element("div").classes("wb-languages").props('role=group aria-label="界面语言"'):
            for locale, label, name in INTERFACE_LANGUAGES:
                tag("button", label).props(
                    f'type=button data-wb-language={locale} lang={locale} '
                    f'aria-label="{name}" title="{name}" aria-pressed={str(locale == "zh-CN").lower()}')


def tip(text: str, help_text: str) -> str:
    """带悬停说明的文字：说明只在需要时出现，不占版面。两段文字都必须已转义。"""
    return f'<span class="wb-tip" title="{help_text}">{text}</span>'
