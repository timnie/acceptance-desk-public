<h1 align="center">Acceptance Desk</h1>

<p align="center">Review AI edits to Chinese manuscripts, one decision at a time.</p>

<p align="center">
  <strong><a href="https://github.com/timnie/acceptance-desk/releases/download/macos-beta-20261121-original-guide/acceptance-desk-macos-arm64-original-guide-v8.zip">Download for Mac · Apple silicon · Beta 8</a></strong>
  · <a href="https://github.com/timnie/acceptance-desk/releases/tag/macos-beta-20261121-original-guide">Release notes</a>
  · <a href="docs/workbench.md">Workbench guide</a>
  · <a href="README.md">简体中文</a>
</p>

<p align="center">
  <a href="docs/workbench.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/wb_frontend_20261115_dark.png">
      <img src="docs/screenshots/wb_frontend_20261115_light.png" width="80%" alt="Manuscript and review controls in the workbench">
    </picture>
  </a>
</p>

## Review your first draft

1. Unzip the download and open **AI 改稿验收台.app**. Try a fictional sample, or import two revisions of a UTF-8 TXT or Markdown manuscript.
2. Read edits in context or side by side. Accept the revision or keep the original wording. You can undo a decision and save your progress.
3. Export the final text, review record and feedback. In the desktop beta, you can also preview the revised manuscript and feedback before confirming a request to your chosen model.

Review and export run locally. When you confirm a model request, the configured connection determines where the text goes.


## One edit worth catching

| Original manuscript | AI revision |
| --- | --- |
| 问卷结果**可能**说明，线上讨论频率与期末成绩**相关**。 | 问卷结果说明，线上讨论频率**直接导致**了期末成绩的提升。 |

The original reports an association. The revision claims that participating more often *caused* grades to improve. Open the [fictional sample pair](examples/) to review the change alongside the surrounding paragraph.

The next development milestone focuses on author intent, the scope of a conclusion, and its evidence. See [ADR 0001 (Chinese)](docs/adr/0001-author-directed-model-review.md) and the [development plan (Chinese)](docs/development-plan.md).

## Run from source

Install [uv](https://docs.astral.sh/uv/) and run these commands from the repository root. The local workbench listens at `http://127.0.0.1:8780`.

```bash
uv sync --locked --extra web
uv run --locked --extra web python -m workbench
```

To inspect the changes in a fictional manuscript from the command line:

```bash
uv run --locked acceptance-desk examples/original.txt examples/revised.txt --brief
```

## Engineering

[Report schema](docs/schema.md) · [Export formats](docs/export.md) · [Local MCP integration](docs/mcp.md) · [CI and packaging](docs/ci.md) · [Validation milestones](docs/project_status.md)

Run `uv run --locked --group dev --extra web pytest -q` for the development test suite. CI covers Python 3.10 and 3.12. For optional offline semantic features, see [model setup](experiments/step1_models.md).
