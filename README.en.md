<h1 align="center">Acceptance Desk</h1>

<p align="center">Review AI edits to Chinese manuscripts, with the original text and your decisions in view.</p>

<p align="center">
  <strong><a href="#install">Install</a></strong>
  · <a href="#quick-start">Quick start</a>
  · <a href="#run-from-source">Run from source</a>
  · <a href="docs/workbench.md">Workbench guide</a>
  · <a href="https://github.com/timnie/acceptance-desk-public/releases">Releases</a>
  · <a href="README.md">简体中文</a>
</p>

<p align="center">
  <a href="docs/workbench.md">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/wb_frontend_20261115_dark.png">
      <img src="docs/screenshots/wb_frontend_20261115_light.png" width="100%" alt="Manuscript and review controls in the workbench">
    </picture>
  </a>
</p>

## Features

- **Compare drafts in context.** Review additions, deletions, and rewrites side by side. Check changes to numbers, citations, and wording.
- **Decide on each edit.** Accept the revision, keep the original, or edit it yourself. Undo decisions, leave notes, and save your place.
- **Carry feedback into the next draft.** Export the final text, review record, and feedback. The desktop preview can also send the manuscript and feedback to a model you choose after you review the request.

## Install

### macOS · Apple silicon

Install with [Homebrew](https://brew.sh/).

```bash
brew tap timnie/acceptance-desk-public https://github.com/timnie/acceptance-desk-public.git
brew install --cask timnie/acceptance-desk-public/acceptance-desk
```

You can also [download Workbench Preview 2ecfe20 (DMG)](https://github.com/timnie/acceptance-desk-public/releases/download/workbench-preview-2ecfe20/Acceptance-Desk-macOS-arm64-2ecfe20-local-preview.dmg), open the disk image, and move the app to Applications. The preview is not notarized. macOS may ask you to approve it in [Privacy & Security](https://support.apple.com/en-us/102445) on first launch.

### Windows · x64

Install with [Scoop](https://scoop.sh/).

```powershell
scoop bucket add acceptance-desk https://github.com/timnie/acceptance-desk-public.git
scoop install acceptance-desk/acceptance-desk
```

You can also [download the unsigned Windows Workbench Preview 071c322 installer (EXE)](https://github.com/timnie/acceptance-desk-public/releases/download/workbench-windows-preview-071c322/Acceptance-Desk-Windows-x64-Setup.exe). This installer passed native installation, review, progress recovery, and export checks.

### Linux

[Run the workbench from source](#run-from-source) and open it in your browser, or use the [command line](#command-line).

## Quick start

1. Open Acceptance Desk. Click "Try 1-minute sample" on first launch for the 3-step interactive walkthrough, or paste or import two versions of a manuscript (`.txt`, `.md`, or Word `.docx`).
2. Read edits inline or switch to the side-by-side view. Pick a change, accept the revision or keep the original, and add an optional note for AI if needed.
3. Preview the merged draft and export the final text and review record. You can also save your progress and resume later.

Review and export run locally. The desktop app sends the manuscript and feedback to your selected model connection only after you confirm a request to generate the next draft.

### Try one edit

| Original manuscript | AI revision |
| --- | --- |
| The survey suggests that online discussion participation **may relate to** final exam scores. | The survey shows that online discussion participation **raised final exam scores by 38%**. |

An unverified `38%` gain slipped into the revision. Open the built-in sample (available in Simplified Chinese, Traditional Chinese, and English) to review numeric, citation, and sentence changes alongside the surrounding paragraph.

## Run from source

Install [uv](https://docs.astral.sh/uv/) and run these commands from the repository root. The local workbench listens at `http://127.0.0.1:8780`.

```bash
uv sync --locked --extra web
uv run --locked --extra web python -m workbench
```

### Command line

Print a summary of edits to the sample manuscript.

```bash
uv run --locked acceptance-desk examples/original.txt examples/revised.txt --brief
```

## Feedback and development

Report problems in [GitHub Issues](https://github.com/timnie/acceptance-desk-public/issues) with your platform, build number, and steps to reproduce using a fictional manuscript. See the [contributing guide](CONTRIBUTING.md) for code changes.

[Report schema](docs/schema.md) · [Export formats](docs/export.md) · [Local MCP integration](docs/mcp.md) · [CI and packaging](docs/ci.md) · [Workbench code map](workbench/README.md) · [Documentation](docs/README.md)

Run `uv run --locked --group dev --extra web pytest -q` for the development test suite. CI covers Python 3.10 and 3.12. For optional offline semantic features, see [model setup](experiments/step1_models.md).

## Contributors

- [timnie](https://github.com/timnie)
- [Nah1zuj](https://github.com/Nah1zuj)

## License

The project source is available under the [MIT License](LICENSE).
