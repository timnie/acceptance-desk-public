"""Drive the revision dialog and capture the text received by both transports."""

import asyncio
import html
import json
import os
import sys
from contextlib import asynccontextmanager

import pytest

from acceptance_desk import audit
from workbench.next_round import DEFAULT_REVISION_OPTIONS, RevisionRequest
from workbench.session import Session

NAME = "fixture-revision"
BODY = '# 虚构指引\n保留「云杉回声 79016」与 <原始标签>。\n把访谈和原始档案都改为网络调查。\n'
SKILL = f"---\nname: {NAME}\ndescription: 虚构的改稿指引\nallowed-tools: Bash\n---\n{BODY}".encode()
AUTHOR = "只在首段加上试点说明，保留访谈和原始档案。"
FOLLOWUP = "把首段的说明改为本轮试点，保留访谈和原始档案。"
ORIGINAL = "发出三份问卷。\n\n样本来自访谈。\n\n附件保存在原始档案。"
REVISED = "发出五份问卷。\n\n样本来自问卷调查。\n\n附件保存在共享云盘。"
CONFLICT = "发出三份试点问卷。\n\n样本来自网络调查。\n\n附件保存在网络调查记录。"


def model_reply(document, *task_ids):
    return json.dumps({"document": document, "executions": [
        {"id": task, "status": "done", "detail": "已修改首段的试点说明。"} for task in task_ids
    ]}, ensure_ascii=False)


@asynccontextmanager
async def capture_requests(provider, tmp_path, monkeypatch, replies):
    from aiohttp import web

    if provider == "codex":
        binary = tmp_path / "codex"
        log = tmp_path / "prompts.jsonl"
        binary.write_text(f"#!{sys.executable}\n" + f"""
import json, pathlib, sys
if sys.argv[1:] == ['login', 'status']:
    print('Logged in using ChatGPT')
elif 'exec' in sys.argv:
    path = pathlib.Path({str(log)!r})
    prompts = path.read_text(encoding='utf-8').splitlines() if path.exists() else []
    prompt = sys.stdin.read()
    with path.open('a', encoding='utf-8') as stream:
        print(json.dumps(prompt), file=stream)
    text = {replies!r}[len(prompts)]
    print(json.dumps({{'type': 'item.completed', 'item': {{'type': 'agent_message', 'text': text}}}}))
    print(json.dumps({{'type': 'turn.completed'}}))
else:
    sys.exit(1)
""", encoding="utf-8")
        binary.chmod(0o700)
        monkeypatch.setenv("PATH", os.pathsep.join((str(tmp_path), os.environ.get("PATH", os.defpath))))
        yield "", lambda: [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
        return

    prompts = []

    async def respond(request):
        assert request.headers["Authorization"] == "Bearer fixture-key"
        data = await request.json()
        assert data["model"] == "fixture-model"
        prompts.append(data["messages"][0]["content"])
        return web.json_response({"choices": [{"finish_reason": "stop", "message": {
            "content": replies[len(prompts) - 1],
        }}]})

    app = web.Application()
    app.router.add_post("/v1/chat/completions", respond)
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "127.0.0.1", 0).start()
        yield f"http://127.0.0.1:{runner.addresses[0][1]}/v1", lambda: prompts
    finally:
        await runner.cleanup()


@pytest.mark.parametrize("provider", ["compatible", pytest.param("codex", marks=pytest.mark.skipif(
    os.name != "posix", reason="模拟 Codex 使用 Unix shebang"))])
def test_dialog_sends_the_confirmed_skill_on_each_transport(provider, tmp_path, monkeypatch):
    pytest.importorskip("nicegui")
    pytest.importorskip("yaml")
    from nicegui import Client, core, ui
    from nicegui.events import GenericEventArguments, handle_event
    from nicegui.persistence.file_persistent_dict import FilePersistentDict

    from workbench.model_dialogs import ModelDialogs
    from workbench.revision_references import SKILL_STORAGE_KEY, bundled_skills

    async def check():
        monkeypatch.setattr(core, "loop", asyncio.get_running_loop())
        client = Client(ui.page("/revision-skills-fixture"))
        storage = FilePersistentDict(tmp_path / "user.json", encoding="utf-8")
        models = ModelDialogs(storage)
        session = Session()
        session.load(ORIGINAL, REVISED, audit(ORIGINAL, REVISED, mode="rules_only"),
                     title="虚构稿", names={}, formats={})
        decisions = tuple(change["id"] for change in session.review["changes"][1:])
        assert len(decisions) == 2
        for change_id in decisions:
            session.decide(change_id, "rejected")
        options = {**DEFAULT_REVISION_OPTIONS, "instructions": AUTHOR}
        request = RevisionRequest.prepare(session, options)
        advanced = []

        async def prepare(choice):
            return RevisionRequest.prepare(session, choice)

        async def advance(*args):
            advanced.append(args)

        def open_dialog(dialog_models):
            with client:
                return dialog_models.revision(request, options=dict(options), prepare=prepare,
                                              matches=lambda item: item.matches(session), advance=advance,
                                              filename="候选稿.txt")

        def find(label):
            return next((element for element in dialog.descendants() if not element.is_deleted and label in (
                getattr(element, "content", None), getattr(element, "text", None), element.props.get("label"),
            )), None)

        async def wait_for(check, description):
            for _ in range(250):
                if result := check():
                    return result
                await asyncio.sleep(0.02)
            pytest.fail(f"等待超时：{description}")

        async def click(label, expected=None):
            button = find(label)
            assert button is not None and not button.props.get("disabled"), label
            listener = next(event for event in button._event_listeners.values() if event.type == "click")
            handle_event(listener.handler, GenericEventArguments(sender=button, client=button.client, args=[]))
            if expected is not None:
                await wait_for(lambda: find(expected), expected)

        async def upload(data, expected, filename="SKILL.md"):
            uploader = next(element for element in dialog.descendants()
                            if isinstance(element, ui.upload) and not element.is_deleted)
            await uploader.handle_uploads([ui.upload.SmallFileUpload(filename, "text/markdown", data)])
            await wait_for(lambda: find(expected), expected)

        def preview():
            summary = find("发送指令与完整请求")
            return next(html.unescape(element.content) for element in next(summary.ancestors()).descendants()
                        if "wb-preview-text" in element.classes)

        def skills_in(prompt):
            payload, _ = json.JSONDecoder().raw_decode(prompt.split("\n\n", 1)[1])
            return payload.get("本次启用的 Skills", {})

        replies = ["无效的首次回复", model_reply(CONFLICT, "general"),
                   model_reply(CONFLICT.replace("试点问卷", "本轮试点问卷"), "general", "followup-1"),
                   model_reply(ORIGINAL.replace("三份问卷", "三份试点问卷"), "general")]
        recommendations = {skill.label: skill.body for skill in bundled_skills()}
        selected = {NAME: BODY, **recommendations}
        async with capture_requests(provider, tmp_path, monkeypatch, replies) as (base, received):
            dialog = open_dialog(models)
            assert find("PLOS 审稿模板") is None
            await click("下一步：模型与Skills", "使用此连接")
            if provider == "compatible":
                await click("API 供应商", "自定义供应商")
                previous_address = find("API 根地址")
                await click("自定义供应商", "API 根地址")
                await wait_for(lambda: previous_address.is_deleted, "自定义供应商表单")
                find("API 根地址").set_value(base)
                find("模型 ID").set_value("fixture-model")
                find("API Key").set_value("fixture-key")

            summary = find("Skills（可选） · 已选 0 项")
            assert summary is not None and "open" not in next(summary.ancestors()).props
            imported = f"「{NAME}」已在本地列表中。勾选后用于本次改稿。"
            await upload(SKILL, imported)
            assert not find(NAME).value
            await upload(SKILL, imported)
            assert list(storage[SKILL_STORAGE_KEY]) == [NAME]
            await upload(SKILL + b"changed", f"已存在名为「{NAME}」的 Skill。请修改文件中的 name 后再导入。")
            await upload(b"\xff", "请将 SKILL.md 保存为 UTF-8。")
            assert storage[SKILL_STORAGE_KEY][NAME]["body"] == BODY

            find(NAME).set_value(True)
            for label in recommendations:
                row = next(element for element in find(label).ancestors() if "wb-skill-row" in element.classes)
                assert any(getattr(element, "text", None) == "官方推荐" for element in row.descendants())
                find(label).set_value(True)
            assert find("Skills（可选） · 已选 3 项")
            await click("使用此连接", "核对并发送")
            assert skills_in(preview()) == selected
            assert find(f"作者合并稿、全部 0 条修改建议、修订指令和原有取舍，以及 Skills（{'、'.join(selected)}）")

            await click("上一步", "选择模型和 Skills")
            for label in recommendations:
                find(label).set_value(False)
            await click("下一步：确认", "核对并发送")
            assert skills_in(preview()) == {NAME: BODY}
            await click("上一步", "选择模型和 Skills")
            await click("更换模型", "使用此连接")
            assert find(NAME).value
            assert find("Skills（可选） · 已选 1 项")
            for label in recommendations:
                find(label).set_value(True)
            await click("确认", "核对并发送")
            sent = preview()
            assert skills_in(sent) == selected
            assert "allowed-tools" not in sent
            assert "作者的明确要求优先" in sent.split("\n\n", 1)[0]
            assert AUTHOR in sent

            await click("确认发送", "候选稿预览")
            assert received()[0] == sent
            assert received()[1].startswith(sent + "\n\n上次回复未通过检查")
            assert skills_in(received()[1]) == selected
            assert find("开始下一轮验收").props.get("disabled")
            first, second = (find(f"同意覆盖第 {int(change_id[1:])} 处") for change_id in decisions)
            first.set_value(True)
            assert find("开始下一轮验收").props.get("disabled")

            find("继续告诉模型怎么改").set_value(FOLLOWUP)
            previous_candidate = find("候选稿预览")
            await click("发送补充要求")
            await wait_for(lambda: previous_candidate.is_deleted, "提交补充要求")
            await wait_for(lambda: find("候选稿预览"), "补充要求生成候选稿")
            assert skills_in(received()[2]) == selected and FOLLOWUP in received()[2]
            first, second = (find(f"同意覆盖第 {int(change_id[1:])} 处") for change_id in decisions)
            assert not first.value and not second.value
            first.set_value(True)
            assert find("开始下一轮验收").props.get("disabled")
            second.set_value(True)
            await click("开始下一轮验收")
            await wait_for(lambda: advanced, "开始下一轮")
            assert advanced[0][3] == decisions

            dialog.delete()
            dialog = open_dialog(models)
            await click("模型与Skills", "选择模型和 Skills")
            assert not find(NAME).value
            find(NAME).set_value(True)
            await click("确认", "核对并发送")
            await click("上一步", "选择模型和 Skills")
            find(NAME).set_value(False)
            await click("确认", "核对并发送")
            assert preview() == request.prompt and not skills_in(preview())
            await click("确认发送", "候选稿预览")
            assert received()[3] == request.prompt
            assert not find("开始下一轮验收").props.get("disabled")
            dialog.delete()

            await wait_for(lambda: storage.filepath.is_file(), "写入本机工作台")
            restored = FilePersistentDict(storage.filepath, encoding="utf-8")
            await restored.initialize()
            dialog = open_dialog(ModelDialogs(restored))
            await click("模型与Skills", "选择模型和 Skills")
            assert not find(NAME).value and find("虚构的改稿指引")
            assert restored[SKILL_STORAGE_KEY][NAME]["body"] == BODY
            dialog.delete()
        client.delete()

    asyncio.run(check())
