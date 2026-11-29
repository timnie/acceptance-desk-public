<h1 align="center">AI 改稿验收台</h1>

<p align="center">把 AI 改过的中文稿与原稿并排读，逐处决定留下哪一句。</p>

<p align="center">
  <strong><a href="https://github.com/timnie/acceptance-desk/releases/download/macos-beta-20261121-original-guide/acceptance-desk-macos-arm64-original-guide-v8.zip">下载 Mac 版 · Apple 芯片 · Beta 8</a></strong>
  · <a href="https://github.com/timnie/acceptance-desk/releases/tag/macos-beta-20261121-original-guide">发行说明</a>
  · <a href="docs/workbench.md">工作台手册</a>
  · <a href="README.en.md">English</a>
</p>

<p align="center">
  <a href="docs/workbench.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/wb_frontend_20261115_dark.png">
      <img src="docs/screenshots/wb_frontend_20261115_light.png" width="80%" alt="工作台中的文稿正文和审阅控件">
    </picture>
  </a>
</p>

## 审阅第一篇稿子

1. 解压后打开 **AI 改稿验收台.app**。可以先试用内置的虚构样稿，也可以导入同一篇稿件的两个 UTF-8 文本版本。
2. 在连续正文或并排视图中检查改动，逐处采用改句或保留原句。中途可以撤销决定、保存进度，下次继续。
3. 导出定稿、审阅记录和给模型的修改意见。桌面 Beta 也支持继续改稿：预览改稿全文与修改意见，确认后发给自己选择的模型。

审阅和导出均在本机完成。确认生成下一稿时，所选模型连接决定文稿的发送目的地。


## 一处值得停下来的改动

| 原稿 | AI 改稿 |
| --- | --- |
| 问卷结果**可能**说明，线上讨论频率与期末成绩**相关**。 | 问卷结果说明，线上讨论频率**直接导致**了期末成绩的提升。 |

「可能」消失了，「相关」变成了因果判断。打开[这对虚构样稿](examples/)，可以连同前后段一起审阅，再决定保留哪一句。

下一阶段聚焦作者意图、结论范围和证据。当前产品方向及分工见 [ADR 0001](docs/adr/0001-author-directed-model-review.md) 和[开发计划](docs/development-plan.md)。

## 从源码运行

安装 [uv](https://docs.astral.sh/uv/)，在仓库根目录运行以下命令，然后访问 `http://127.0.0.1:8780`。

```bash
uv sync --locked --extra web
uv run --locked --extra web python -m workbench
```

也可以在命令行查看虚构样稿的修改摘要：

```bash
uv run --locked acceptance-desk examples/original.txt examples/revised.txt --brief
```

## 开发与验证

[报告结构](docs/schema.md) · [导出格式](docs/export.md) · [本地 MCP 接入](docs/mcp.md) · [持续集成与打包](docs/ci.md) · [Windows 桌面版](docs/windows_desktop.md) · [验收进度](docs/project_status.md)

运行 `uv run --locked --group dev --extra web pytest -q` 执行开发测试。CI 覆盖 Python 3.10 和 3.12。可选的离线语义功能见[模型配置](experiments/step1_models.md)。
