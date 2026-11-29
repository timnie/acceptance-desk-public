"""首次审阅示例与贴在工作台控件旁的帮助。"""

from __future__ import annotations

import html
from dataclasses import dataclass
from typing import Literal

from nicegui import ui
from nicegui.element import Element


from .controls import button, focus_in, tag
from .view import DECISION_ZH


# The sample is isolated from the current document and its saved progress.
_EXAMPLE = {
    "rejected": (
        "原稿",
        "问卷结果可能说明，线上讨论频率",
        "与期末成绩相关。",
    ),
    "accepted": (
        "AI 改稿",
        "问卷结果说明，线上讨论频率",
        "直接导致了期末成绩的提升。",
    ),
}


def first_review(import_manuscripts, open_example) -> None:
    def sample_sentence(choice: str) -> str:
        _, before, change = _EXAMPLE[choice]
        return f"{before}<strong>{change}</strong>"

    def choose(choice: str) -> None:
        for key, control in decisions.items():
            control.props(f'aria-pressed={str(key == choice).lower()}')
        feedback.set_content(
            "你保留了原稿。样例中的问卷只能说明两者有关联。"
            if choice == "rejected" else
            "你采用了 AI 改稿。它声称有因果关系，但样例中的问卷只支持相关。可以重新选择。"
        )
        output.set_content(sample_sentence(choice))
        result.set_visibility(True)
        announcement.set_text(feedback.content)

    def toggle() -> None:
        visible = not panel.visible
        panel.set_visibility(visible)
        practice.props(f'aria-expanded={str(visible).lower()}')
        if visible:
            focus_in(card, ".wb-practice-title", scroll=True)

    with ui.element("section").classes("wb-onboarding").props('aria-label="试审一处 AI 改动"') as card:
        tag("p", "AI 润色后，交稿前检查它有没有改偏。你决定每处保留原稿还是采用改稿，再导出合并稿。", "wb-onboarding-intro")
        tag("p", "与成绩相关 → 直接导致成绩提升", "wb-onboarding-example")
        with ui.element("div").classes("wb-actions wb-onboarding-actions"):
            practice = button("试审这一处", toggle, "wb-btn primary")
            button("导入我的两版文稿", import_manuscripts)
        with ui.element("section").classes("wb-practice") as panel:
            panel.set_visibility(False)
            practice.props(f'aria-controls={panel.html_id} aria-expanded=false')
            tag("h2", "试审一处 AI 改动", "wb-practice-title").props("tabindex=-1")
            tag("p", "这是一份虚构示例。假设问卷只能说明两者有关联，你想在合并稿里留下哪句？")
            decisions = {}
            with ui.element("div").classes("wb-practice-pair"):
                for choice, (label, *_) in _EXAMPLE.items():
                    with ui.element("div").classes("wb-practice-option"):
                        tag("h3", label)
                        tag("p", sample_sentence(choice), "wb-practice-sentence")
                        decisions[choice] = button(DECISION_ZH[choice], lambda key=choice: choose(key)).props(
                            "aria-pressed=false")
            announcement = ui.label("").classes("wb-sr-only").props("role=status aria-live=polite")
            with ui.element("div").classes("wb-practice-result") as result:
                result.set_visibility(False)
                tag("h3", "合并稿将使用")
                output = tag("p", "", "wb-practice-sentence")
                feedback = tag("p", "", "wb-practice-feedback")
                button("继续审阅完整示例", open_example, "wb-link")


@dataclass(frozen=True)
class GuideStep:
    target: Element
    title: str
    description: str
    placement: Literal["below", "above", "inside"] = "below"
    align: str = "left"
    anchor: Element | None = None


class Guide:
    def __init__(self) -> None:
        self.steps: list[GuideStep] = []
        self.notes: list[ui.menu] = []
        self.current: int | None = None
        self.opener: Element | None = None

    def mount(self, steps: list[GuideStep], opener: Element) -> None:
        self.opener = opener
        self.current = None
        self.steps = steps
        self.notes = [self._note(step, index) for index, step in enumerate(steps)]

    def open(self) -> None:
        self._show(0)

    def _note(self, step: GuideStep, index: int) -> ui.menu:
        heading, edge, x, y = {"below": ("bottom", "top", 0, 8), "above": ("top", "bottom", 0, 8),
                               "inside": ("top", "top", -12, -48)}[step.placement]
        anchor = step.anchor if step.anchor is not None else step.target
        with ui.menu().classes("wb-guide-note").props(
            f'no-parent-event persistent no-refocus role=dialog aria-label="{step.title}" '
            f'target="#{anchor.html_id}" anchor="{heading} {step.align}" self="{edge} {step.align}" '
            f':offset="[{x},{y}]" :transition-duration=0'
        ) as note:
            note.on("keydown.esc.prevent.stop", self.dismiss, [])
            with ui.element("div").classes("wb-guide-note-head"):
                ui.html(html.escape(step.title), tag="h2")
                ui.button(icon="close", color=None, on_click=self.dismiss).classes("wb-guide-close").props(
                    'flat dense aria-label="结束引导"')
            ui.html(html.escape(step.description), tag="p")
            with ui.element("div").classes("wb-guide-note-footer"):
                ui.label(f"{index + 1} / {len(self.steps)}").classes("wb-num").props(
                    f'aria-label="第 {index + 1} 步，共 {len(self.steps)} 步"')
                advance = button("完成" if index + 1 == len(self.steps) else "下一步",
                                 lambda: self._advance(index), "wb-btn primary").props("data-autofocus")
            note.on("show", lambda: advance.run_method("focus", {"preventScroll": True}), [])
        return note

    def _show(self, index: int) -> None:
        self._close_note()
        self.current = index
        target = self.steps[index].target
        target.classes(add="wb-guide-target")
        self.notes[index].open()

    def _advance(self, index: int) -> None:
        if self.current != index:
            return
        if index + 1 < len(self.steps):
            self._show(index + 1)
        else:
            self._close_note()
            self._focus_opener()

    def dismiss(self) -> None:
        self._close_note()
        self._focus_opener()

    def _close_note(self) -> None:
        if self.current is not None:
            self.notes[self.current].close()
            self.steps[self.current].target.classes(remove="wb-guide-target")
            self.current = None

    def _focus_opener(self) -> None:
        if self.opener is not None and not self.opener.is_deleted:
            self.opener.run_method("focus", {"preventScroll": True})
