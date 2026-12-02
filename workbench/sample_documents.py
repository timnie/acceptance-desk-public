"""Bundled example documents and their review decisions when switching language."""

from pathlib import Path

from review_ui import state

from .session import Session

ROOT = Path(__file__).resolve().parent
BUNDLED_EXAMPLES = ROOT / "examples"
EXAMPLE_TITLES = {
    "zh-CN": {"short": "线上讨论与课程成绩（虚构示例）", "long": "社区图书馆使用与阅读习惯（虚构示例）"},
    "zh-TW": {"short": "線上討論與課程成績（虛構範例）", "long": "社區圖書館使用與閱讀習慣（虛構範例）"},
    "en": {
        "short": "Online discussion and course grades (fictional example)",
        "long": "Community library use and reading habits (fictional example)",
    },
}


def load_example(kind: str, language: str) -> tuple[str, dict[str, str], dict[str, str]]:
    if language == "zh-CN":
        directory = BUNDLED_EXAMPLES if (BUNDLED_EXAMPLES / "original.txt").is_file() else ROOT.parent / "examples"
    else:
        directory = BUNDLED_EXAMPLES / language
    prefix = "long_" if kind == "long" else ""
    names = {side: f"{prefix}{side}.txt" for side in ("original", "revised")}
    texts = {side: (directory / name).read_text(encoding="utf-8") for side, name in names.items()}
    return EXAMPLE_TITLES[language][kind], names, texts


def identify_sample(title: str | None) -> tuple[str, str] | None:
    for lang, titles in EXAMPLE_TITLES.items():
        for kind, sample_title in titles.items():
            if sample_title == title:
                return lang, kind
    return None


def detect_sample(sess: Session) -> tuple[str, str] | None:
    return identify_sample(sess.title)


def detect_sample_kind(sess: Session) -> str | None:
    sample = detect_sample(sess)
    return sample[1] if sample is not None else None


def can_switch_example_language(sess: Session) -> bool:
    if sess.review is None or sess.rounds or sess.drafts:
        return False
    for change in sess.review["changes"]:
        dec = change["decision"]
        if dec["status"] not in ("pending", "accepted", "rejected"):
            return False
        if (dec.get("note") or "").strip():
            return False
    return True


def apply_example_language(sess: Session, kind: str, target_language: str, report: dict,
                           title: str, file_names: dict[str, str], texts: dict[str, str]) -> None:
    decisions = {
        c["id"]: c["decision"]["status"]
        for c in (sess.review["changes"] if sess.review is not None else ())
        if c["decision"]["status"] in ("accepted", "rejected")
    }
    prev_cur = sess.cur
    prev_display = sess.display
    prev_flt = sess.flt
    prev_auto = sess.auto_advance
    prev_save = sess.save_enabled
    sess.load(texts["original"], texts["revised"], report, title=title, names=file_names,
              formats=dict.fromkeys(texts, "txt"))
    sess.display = prev_display
    sess.auto_advance = prev_auto
    sess.save_enabled = prev_save
    changes = sess.by_id
    for cid, status in decisions.items():
        if cid in changes:
            state.set_decision(sess.review, cid, status)
    if prev_flt in state.FILTERS:
        sess.flt = prev_flt
    if prev_cur in changes:
        sess.cur = prev_cur
    sess.persist()
