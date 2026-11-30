"""首次使用说明卡片与工作台内的三步实操引导。"""

from __future__ import annotations

import html
import inspect
from collections.abc import Callable, MutableMapping
from dataclasses import dataclass
from typing import Literal

from nicegui import ui
from nicegui.element import Element

from .controls import button, tag

GUIDE_KEY = "workbench_guide"
WALKTHROUGH_KEY = "workbench_walkthrough"

WalkthroughStage = Literal["decide", "inspect", "export", "done"]
WalkthroughAction = Literal["decided", "inspected", "exported"]

STAGE_ORDER: tuple[WalkthroughStage, ...] = ("decide", "inspect", "export")
STAGE_LABELS: dict[WalkthroughStage, str] = {
    "decide": "做出第一个决定",
    "inspect": "对照检查改动",
    "export": "预览与导出定稿",
}
_TRANSITIONS: dict[tuple[WalkthroughStage, WalkthroughAction], WalkthroughStage] = {
    ("decide", "decided"): "inspect",
    ("inspect", "inspected"): "export",
    ("export", "exported"): "done",
}
_NEXT_STAGE: dict[WalkthroughStage, WalkthroughStage | None] = {
    "decide": "inspect",
    "inspect": "export",
    "export": "done",
    "done": None,
}
_DEFAULT_FEEDBACK: dict[WalkthroughAction, str] = {
    "decided": "已记下你的第一个决定，正文已更新并自动跳到下一处，随时可按撤销返回。",
    "inspected": "已切换查看方式，你可以随时左右对照两版原文。",
    "exported": "",
}


@dataclass
class WalkthroughState:
    """工作台三步实操引导的状态机，不依赖界面框架，便于单元测试。"""

    storage: MutableMapping
    stage: WalkthroughStage | None = None
    last_feedback: str = ""
    sample_kind: Literal["short", "long"] | None = None
    _force_on_next_enter: bool = False

    @property
    def is_sample(self) -> bool:
        return self.sample_kind is not None

    def request_on_next_enter(self, *, sample_kind: Literal["short", "long"] | None = "short") -> None:
        self.sample_kind = sample_kind
        self._force_on_next_enter = True

    def enter_workbench(
        self,
        *,
        has_changes: bool,
        sample_kind: Literal["short", "long"] | None = None,
        preserve: bool = False,
    ) -> bool:
        self.sample_kind = sample_kind
        forced = self._force_on_next_enter
        self._force_on_next_enter = False
        if not has_changes:
            self.stage = None
            self.last_feedback = ""
            return False
        if preserve:
            return self.stage is not None
        if forced or self.storage.get(WALKTHROUGH_KEY) != "done":
            self.stage = "decide"
            self.last_feedback = ""
            return True
        self.stage = None
        self.last_feedback = ""
        return False

    def record(self, action: WalkthroughAction, *, detail: str = "") -> bool:
        if self.stage is None:
            return False
        nxt = _TRANSITIONS.get((self.stage, action))
        if nxt is None:
            return False
        self.stage = nxt
        self.last_feedback = detail or _DEFAULT_FEEDBACK[action]
        if nxt == "done":
            self.storage[WALKTHROUGH_KEY] = "done"
        return True

    def advance(self) -> bool:
        if self.stage is None:
            return False
        nxt = _NEXT_STAGE[self.stage]
        self.stage = nxt
        self.last_feedback = ""
        if nxt in ("done", None):
            self.storage[WALKTHROUGH_KEY] = "done"
        return True

    def dismiss(self) -> None:
        self.stage = None
        self.last_feedback = ""
        self.storage[WALKTHROUGH_KEY] = "done"

    def restart(self, *, has_changes: bool, sample_kind: Literal["short", "long"] | None = None) -> bool:
        self.sample_kind = sample_kind
        if not has_changes:
            self.stage = None
            self.last_feedback = ""
            return False
        self.stage = "decide"
        self.last_feedback = ""
        return True

    def step_status(self, step: WalkthroughStage) -> Literal["done", "current", "upcoming"]:
        if self.stage == "done":
            return "done"
        if self.stage is None:
            return "upcoming"
        current_index = STAGE_ORDER.index(self.stage)
        step_index = STAGE_ORDER.index(step)
        if step_index < current_index:
            return "done"
        if step_index == current_index:
            return "current"
        return "upcoming"


async def _invoke(callback: Callable | None) -> None:
    if callback is None:
        return
    result = callback()
    if inspect.isawaitable(result):
        await result


class Guide:
    def __init__(self, storage: MutableMapping) -> None:
        self.storage = storage
        self.walkthrough = WalkthroughState(storage)
        self.opener: Element | None = None
        self.welcome: ui.dialog | None = None
        self._try_example: Callable | None = None
        self._change_document: Callable | None = None
        self._shell: Element | None = None
        self._strip: Element | None = None
        self._targets: dict[WalkthroughStage, tuple[Element, ...]] = {}
        self._highlighted: list[Element] = []
        self._has_changes = False
        self._sample_kind: Literal["short", "long"] | None = None

    def mount_import(self, opener: Element, *, try_example: Callable | None = None) -> bool:
        """载入页绑定欢迎卡片。首次打开时自动展示，返回是否需要给欢迎窗保留焦点。"""
        self._clear_highlights()
        self._shell = None
        self._strip = None
        self._targets = {}
        self._change_document = None
        self.opener = opener
        self._try_example = try_example
        self.welcome = self._build_welcome()
        if GUIDE_KEY not in self.storage:
            self.storage[GUIDE_KEY] = "seen"
            self.open()
            return True
        return False

    def mount_workbench(
        self,
        shell: Element,
        strip: Element,
        *,
        targets: dict[WalkthroughStage, tuple[Element, ...]],
        has_changes: bool,
        sample_kind: Literal["short", "long"] | None = None,
        change_document: Callable | None = None,
        preserve: bool = False,
    ) -> None:
        """工作台绑定非阻塞实操引导条。不抢占键盘焦点，不遮挡按钮。"""
        self._clear_highlights()
        self.welcome = None
        self._try_example = None
        self.opener = shell
        self._shell = shell
        self._strip = strip
        self._targets = targets
        self._has_changes = has_changes
        self._sample_kind = sample_kind
        self._change_document = change_document
        self.walkthrough.enter_workbench(has_changes=has_changes, sample_kind=sample_kind, preserve=preserve)
        self._render_strip()

    def request_guided_sample(self) -> None:
        self.storage[GUIDE_KEY] = "seen"
        self.walkthrough.request_on_next_enter(sample_kind="short")

    def open(self) -> None:
        if self.welcome is not None and not self.welcome.is_deleted:
            self.welcome.open()
            return
        self.restart_walkthrough()

    def restart_walkthrough(self) -> None:
        if self._strip is None or self._strip.is_deleted:
            return
        if not self.walkthrough.restart(has_changes=self._has_changes, sample_kind=self._sample_kind):
            ui.notify("当前文稿没有待核对的文字改动。")
            return
        self._render_strip()

    def notify(self, action: WalkthroughAction, *, detail: str = "") -> None:
        if self._strip is None or self._strip.is_deleted:
            return
        if self.walkthrough.record(action, detail=detail):
            self._render_strip()

    def dismiss(self) -> None:
        self.storage[GUIDE_KEY] = "seen"
        self.walkthrough.dismiss()
        self._render_strip()
        if self.opener is not None and not self.opener.is_deleted:
            self.opener.run_method("focus", {"preventScroll": True})

    def _advance(self) -> None:
        if self.walkthrough.advance():
            self._render_strip()

    def _build_welcome(self) -> ui.dialog:
        start_sample = False

        async def begin_sample() -> None:
            nonlocal start_sample
            start_sample = True
            self.request_guided_sample()
            dialog.close()

        async def closed() -> None:
            nonlocal start_sample
            self.storage[GUIDE_KEY] = "seen"
            if start_sample:
                start_sample = False
                await _invoke(self._try_example)
            else:
                self.storage[WALKTHROUGH_KEY] = "done"
                if self.opener is not None and not self.opener.is_deleted:
                    self.opener.run_method("focus", {"preventScroll": True})

        with ui.dialog().props('aria-label="新手教程"') as dialog:
            with ui.element("div").classes("wb-dialog wb-guide-welcome"):
                with ui.element("div").classes("wb-guide-welcome-head"):
                    tag("h2", "AI 改完稿，先在这里逐处验收")
                    with ui.element("div").classes("wb-languages").props('role=group aria-label="界面语言"'):
                        for locale, label, name in (("zh-CN", "简", "简体中文"), ("zh-TW", "繁", "繁體中文"), ("en", "EN", "English")):
                            tag("button", label).props(
                                f'type=button data-wb-language={locale} lang={locale} '
                                f'aria-label="{name}" title="{name}" aria-pressed={str(locale == "zh-CN").lower()}')
                tag("p", "把你写的原稿和 AI 改稿放在一起，逐处核对它有没有改偏，决定留下哪一句，最后一键合并成定稿。")
                with ui.element("div").classes("wb-welcome-demo"):
                    with ui.element("div").classes("wb-welcome-demo-row"):
                        tag("span", "原稿", "wb-welcome-demo-label")
                        with ui.element("p").classes("wb-welcome-demo-text wb-serif"):
                            tag("span", "问卷结果说明：线上讨论频率")
                            tag("del", "可能与期末成绩相关。", "ad-del")
                    with ui.element("div").classes("wb-welcome-demo-row"):
                        tag("span", "AI 改稿", "wb-welcome-demo-label")
                        with ui.element("p").classes("wb-welcome-demo-text wb-serif"):
                            tag("span", "问卷结果说明：线上讨论频率")
                            tag("ins", "直接导致了期末成绩的提升。", "ad-ins")
                    tag("p", "「可能相关」被悄悄改成了「直接导致」。验收台会标出这类变化，由你逐处决定保留原稿还是采用改稿。", "wb-welcome-demo-note")
                with ui.element("div").classes("wb-actions wb-end"):
                    button("跳过", dialog.close)
                    if self._try_example is not None:
                        button("用示例体验（1 分钟）", begin_sample, "wb-btn primary").props("data-autofocus")
        dialog.on("hide", closed, [])
        return dialog

    def _clear_highlights(self) -> None:
        for element in self._highlighted:
            if not element.is_deleted:
                element.classes(remove="wb-guide-target")
        self._highlighted.clear()

    def _highlight(self, stage: WalkthroughStage | None) -> None:
        self._clear_highlights()
        if stage is None or stage not in self._targets:
            return
        for element in self._targets[stage]:
            if not element.is_deleted:
                element.classes(add="wb-guide-target")
                self._highlighted.append(element)

    def _render_strip(self) -> None:
        if self._strip is None or self._strip.is_deleted:
            return
        stage = self.walkthrough.stage
        self._highlight(stage)
        self._strip.clear()
        if stage is None:
            self._strip.set_visibility(False)
            if self._shell is not None and not self._shell.is_deleted:
                self._shell.classes(remove="wb-has-guide")
            return
        self._strip.set_visibility(True)
        if self._shell is not None and not self._shell.is_deleted:
            self._shell.classes(add="wb-has-guide")
        with self._strip:
            with ui.element("div").classes("wb-walkthrough-steps").props('role=list aria-label="上手步骤"'):
                for index, step in enumerate(STAGE_ORDER, start=1):
                    status = self.walkthrough.step_status(step)
                    with ui.element("div").classes(f"wb-walkthrough-step {status}").props("role=listitem"):
                        tag("span", "✓" if status == "done" else str(index), "wb-walkthrough-badge").props("aria-hidden=true")
                        tag("span", STAGE_LABELS[step])
            with ui.element("div").classes("wb-walkthrough-body"):
                if self.walkthrough.last_feedback:
                    tag("div", html.escape(self.walkthrough.last_feedback), "wb-walkthrough-feedback").props("role=status")
                if stage == "decide":
                    if self.walkthrough.sample_kind == "short":
                        tag("p", "看右侧第 1 处：AI 把「可能…相关」改成了「直接导致」。点右侧「保留原稿」或「采用改稿」做出第一个决定。")
                    else:
                        tag("p", "看右侧当前修改卡片，对比原稿与改稿，点「采用改稿」或「保留原稿」做出第一个决定。")
                elif stage == "inspect":
                    tag("p", "点顶部「并排对校」可左右对照全文，也可点左侧「修改目录」或正文里的数字跳到另一处。现在试着点一下。")
                elif stage == "export":
                    tag("p", "点顶部「预览」可看按你的决定合并后的完整文稿，点「导出」下载定稿。想让 AI 按意见再改一轮时再点「生成新稿」。现在试试「预览」或「导出」。")
                else:
                    if self.walkthrough.is_sample:
                        tag("p", "你已走通完整审阅流程。可以继续审完这份示例，或直接导入你自己的两版文稿。")
                    else:
                        tag("p", "你已走通完整审阅流程。可以继续逐处审阅，随时按撤销调整决定。")
            with ui.element("div").classes("wb-walkthrough-actions"):
                if stage == "done":
                    if self.walkthrough.is_sample and self._change_document is not None:
                        button("导入我的文稿", lambda: _invoke(self._change_document), "wb-btn primary")
                    button("知道了", self.dismiss)
                else:
                    button("下一步" if stage != "export" else "完成引导", self._advance)
                    button("收起引导", self.dismiss, "wb-link")
