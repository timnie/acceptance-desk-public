"""Register the NiceGUI page and coordinate browser and desktop sessions."""

from __future__ import annotations

import hashlib
import os
import secrets
from pathlib import Path

from nicegui import app, run, ui

from acceptance_desk import ReviewDataError
from acceptance_desk.rule_classifier import RuleClassifier
from review_ui import state

from .controls import INTERFACE_LANGUAGES, appearance_menu as appearance_menu
from .guidance import Guide
from .import_page import import_view
from .model_connection import loopback
from .model_dialogs import ModelDialogs
from .review_page import MODEL_NAME, workbench_view
from .sample_documents import (
    BUNDLED_EXAMPLES as BUNDLED_EXAMPLES,
    EXAMPLE_TITLES as EXAMPLE_TITLES,
    apply_example_language,
    can_switch_example_language,
    detect_sample,
    load_example,
)
from .session import STORE_KEY, Session, audit_documents

ROOT = Path(__file__).resolve().parent
BUNDLED_EXAMPLES = ROOT / "examples"
STYLE = ROOT / "style.css"
_beta_model: RuleClassifier | None = None
desktop_page_setup = None
PROSE_ASSETS = ROOT / "assets" / "prose"
PROSE_URL = "/_workbench/prose/" + hashlib.sha256((PROSE_ASSETS / "manifest.json").read_bytes()).hexdigest()[:12]
app.add_static_files(PROSE_URL, PROSE_ASSETS)
LOCALE_ASSETS = ROOT / "assets" / "locale"
LOCALE_URL = "/_workbench/locale/" + hashlib.sha256(
    (LOCALE_ASSETS / "interface.js").read_bytes() + (LOCALE_ASSETS / "messages.js").read_bytes()
).hexdigest()[:12]
app.add_static_files(LOCALE_URL, LOCALE_ASSETS)
APPEARANCE_KEY = "workbench_appearance"
LANGUAGE_KEY = "workbench_language"


@ui.page("/")
async def index() -> None:
    storage = app.storage.user
    languages = {code for code, _, _ in INTERFACE_LANGUAGES}

    language = storage.get(LANGUAGE_KEY)
    if not isinstance(language, str) or language not in languages:
        language = "zh-CN"

    viewing_historical = False

    async def switch_loaded_example(target: str) -> None:
        sample = detect_sample(sess)
        if sample is None or sample[0] == target:
            return
        if not can_switch_example_language(sess):
            ui.notify("已切换界面语言；当前示例包含手写编辑或意见，保留当前正文。", timeout=5000)
            return
        _, kind = sample
        title, file_names, texts = load_example(kind, target)
        report = await run.io_bound(audit_documents, texts["original"], texts["revised"])
        if language != target or sess.review is None or viewing_historical:
            return
        if detect_sample(sess) != sample or not can_switch_example_language(sess):
            return
        apply_example_language(sess, kind, target, report, title, file_names, texts)
        show_workbench(preserve_guide=True)

    async def save_language(event) -> None:
        nonlocal language
        if isinstance(event.args, str) and event.args in languages:
            language = event.args
            storage[LANGUAGE_KEY] = language
            if sess.review is not None and not viewing_historical:
                await switch_loaded_example(language)

    ui.add_head_html(f'<meta name="workbench-language" content="{language}">')
    ui.add_css(STYLE)
    ui.add_head_html(f'<script type="module" src="{PROSE_URL}/prose_history.js"></script>')
    ui.add_head_html(f'<script type="module" src="{LOCALE_URL}/interface.js"></script>')
    ui.colors(primary="#0071e3")
    ui.page_title("验收台")
    storage.setdefault(APPEARANCE_KEY, None)
    dark = ui.dark_mode(None).bind_value(storage, APPEARANCE_KEY)
    sess = Session(storage, beta_model=_beta_model)
    client = ui.context.client
    native = desktop_page_setup is not None
    if native:
        desktop_page_setup()
    request = client.request
    local_address = request.url.hostname or ""
    local_client = request.client.host if request.client else ""
    host = "127.0.0.1" if native else os.environ.get("ACCEPTANCE_DESK_HOST", "127.0.0.1")
    models = ModelDialogs(storage) if loopback(host) and loopback(local_address) and loopback(local_client) else None
    if models is not None:
        client.on_delete(models.dispose)
    guide = Guide(storage)
    root = ui.element("div").classes("w-full").props("data-wb-interface")
    root.on("workbench-language", save_language, js_handler="event => emit(event.detail)")

    def show_workbench(message: str | None = None, *, preserve_guide: bool = False) -> None:
        nonlocal viewing_historical
        viewing_historical = False
        root.clear()
        with root:
            workbench_view(sess, show_import, message, dark, guide=guide, models=models, rerender=show_workbench,
                           switch_round=show_round, preserve_guide=preserve_guide)

    async def show_round(index: int) -> None:
        nonlocal viewing_historical
        if index == len(sess.rounds):
            show_workbench()
            return
        saved_round = sess.rounds[index]
        source_view = tuple(root.default_slot.children)
        history = Session(beta_model=_beta_model)
        history.save_enabled = False
        try:
            report = await run.io_bound(audit_documents, saved_round["original"], saved_round["revised"])
            history.load_snapshot(saved_round, report)
        except (KeyError, TypeError, ValueError, ReviewDataError, state.ReviewError):
            ui.notify("这一轮没能打开，当前进度仍在。", type="negative")
            return
        if tuple(root.default_slot.children) != source_view:
            return
        history.rounds = sess.rounds
        viewing_historical = True
        root.clear()
        with root:
            workbench_view(history, show_import, dark=dark, switch_round=show_round, viewed_round=index)

    async def resume_saved() -> bool:
        saved = storage.get(STORE_KEY)
        if not saved:
            return False
        try:
            report = await run.io_bound(audit_documents, saved["original"], saved["revised"])
            if saved is not storage.get(STORE_KEY):
                ui.notify("本机进度刚有更新，请重新打开。", type="warning")
                return False
            message = sess.restore_project(saved, report)
        except (KeyError, TypeError, ValueError, ReviewDataError, state.ReviewError):
            ui.notify("本机进度没能恢复，存档仍保留。", type="warning", timeout=0)
            return False
        sample = detect_sample(sess)
        if sample is not None and sample[0] != language and can_switch_example_language(sess):
            _, kind = sample
            title, file_names, texts = load_example(kind, language)
            localized_report = await run.io_bound(audit_documents, texts["original"], texts["revised"])
            apply_example_language(sess, kind, language, localized_report, title, file_names, texts)
        show_workbench(message)
        return True

    def show_import() -> None:
        nonlocal viewing_historical
        viewing_historical = False
        client.desktop_autosave = None
        sess.review = None
        root.clear()
        saved = storage.get(STORE_KEY)
        with root:
            import_view(sess, show_workbench, dark, interface_language=lambda: language, guide=guide, models=models,
                        resume=resume_saved if isinstance(saved, dict) else None,
                        saved_title=saved.get("title") if isinstance(saved, dict) else None,
                        saved_at=saved.get("saved_at", "") if isinstance(saved, dict) else "")

    if native:
        show_import()
    elif not await resume_saved():
        show_import()


def _storage_secret(path: Path | None = None) -> str:
    """浏览器会话 cookie 的签名密钥：首次运行时生成，存在用户主目录，不进仓库。"""
    if path is None and os.environ.get("ACCEPTANCE_DESK_SECRET"):
        return os.environ["ACCEPTANCE_DESK_SECRET"]
    path = path or Path.home() / ".acceptance-desk" / "web-secret"
    if not path.is_file():
        path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        path.write_text(secrets.token_urlsafe(32), encoding="utf-8")
        path.chmod(0o600)
    return path.read_text(encoding="utf-8").strip()


def load_beta_model(model_path: str | Path | None) -> None:
    global _beta_model
    try:
        _beta_model = RuleClassifier.read(Path(model_path).expanduser()) if model_path else None
    except (OSError, ValueError) as exc:
        raise SystemExit(f"无法启动{MODEL_NAME}。{exc}") from exc


def main() -> None:
    load_beta_model(os.environ.get("ACCEPTANCE_DESK_BETA_MODEL"))
    host = os.environ.get("ACCEPTANCE_DESK_HOST", "127.0.0.1")
    port = int(os.environ.get("ACCEPTANCE_DESK_PORT", "8780"))
    ui.run(host=host, port=port, title="验收台", language="zh-CN", reload=False, show=False, dark=None,
           storage_secret=_storage_secret())
