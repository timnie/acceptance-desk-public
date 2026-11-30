"""Built-in and locally imported text skills for manuscript revision."""

import re
from dataclasses import dataclass, replace
from functools import cache
from pathlib import Path


@dataclass(frozen=True)
class RevisionSkill:
    name: str
    description: str
    body: str
    display_name: str = ""
    display_description: str = ""

    @property
    def label(self) -> str:
        return self.display_name or self.name


SKILL_STORAGE_KEY = "workbench_revision_skills"
_FRONTMATTER = re.compile(r"\A---[ \t]*\r?\n(.*?)^---[ \t]*(?:\r?\n|$)", re.DOTALL | re.MULTILINE)
_SKILL_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def read_skill(filename: str, data: bytes) -> RevisionSkill:
    # YAML is included with the optional workbench dependencies.
    import yaml

    if filename != "SKILL.md":
        raise ValueError("请选择名为 SKILL.md 的文件。")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError("请将 SKILL.md 保存为 UTF-8。") from None
    match = _FRONTMATTER.match(text)
    if match is None:
        raise ValueError("SKILL.md 开头需要用两行 --- 包住名称和简介。")
    try:
        metadata = yaml.compose(match[1], Loader=yaml.SafeLoader)
    except (yaml.YAMLError, RecursionError):
        raise ValueError("SKILL.md 开头的 YAML 格式无效。") from None
    if not isinstance(metadata, yaml.MappingNode):
        raise ValueError("SKILL.md 开头需要提供 name 和 description。")
    fields = {}
    for key, value in metadata.value:
        if not isinstance(key, yaml.ScalarNode) or key.value not in {"name", "description"}:
            continue
        if key.value in fields or not isinstance(value, yaml.ScalarNode) or value.tag != "tag:yaml.org,2002:str":
            raise ValueError("name 和 description 各需填写一次，且必须是文字。")
        fields[key.value] = value.value.strip()

    name = fields.get("name", "")
    if len(name) > 64 or not _SKILL_NAME.fullmatch(name):
        raise ValueError("name 最多 64 字符，只能用小写字母、数字和分隔用的单个连字符。")
    description = fields.get("description", "")
    if not 1 <= len(description) <= 1024:
        raise ValueError("description 需为 1–1024 字符。")
    body = text[match.end():]
    if not body.strip() or "\x00" in body:
        raise ValueError("SKILL.md 需要包含有效的改稿指引正文。")
    return RevisionSkill(name, description, body)


@cache
def bundled_skills() -> tuple[RevisionSkill, ...]:
    directory = Path(__file__).with_name("revision_skills")
    return tuple(
        replace(read_skill("SKILL.md", (directory / name / "SKILL.md").read_bytes()),
                display_name=label, display_description=description)
        for name, label, description in (
            ("plos-peer-review", "PLOS 审稿模板", ""),
            ("academic-paper-reviewer", "Academic Research Skills · Academic Paper Reviewer",
             "从期刊适配、研究方法和核心论证等角度模拟同行评审。"),
        )
    )


def revision_skills(storage) -> dict[str, RevisionSkill]:
    catalog = {skill.label: skill for skill in bundled_skills()}
    for name, skill in storage.get(SKILL_STORAGE_KEY, {}).items():
        catalog[name] = RevisionSkill(name, skill["description"], skill["body"])
    return catalog


def import_skill(storage, filename: str, data: bytes) -> RevisionSkill:
    skill = read_skill(filename, data)
    catalog = revision_skills(storage)
    existing = catalog.get(skill.name) or next((item for item in bundled_skills() if item.name == skill.name), None)
    if existing is not None:
        if (existing.description, existing.body) == (skill.description, skill.body):
            return existing
        raise ValueError(f"已存在名为「{existing.label}」的 Skill。请修改文件中的 name 后再导入。")
    saved = dict(storage.get(SKILL_STORAGE_KEY, {}))
    saved[skill.label] = {"description": skill.description, "body": skill.body}
    storage[SKILL_STORAGE_KEY] = saved
    return skill
