# 本地 MCP 与插件准备

`mcp_server.py` 的本地 stdio 工具 `audit_texts(original, revised, mode)` 接收两版文本，直接调用共享的 `audit()` 并返回 schema v0.1 报告。审计在本机执行，各条修改均待作者决定。

## 维护者启动

```bash
uv sync --locked --extra mcp
uv run --locked --no-dev --extra mcp acceptance-desk-mcp
```

启动后等待标准输入上的 MCP 请求，终端没有网页是正常行为。可选模式为 `auto`、`rules_only`、`full`；模型路径通过 `ACCEPTANCE_DESK_MODEL_CACHE` 指定，只读本地权重。服务仅实现 stdio，不开放 HTTP 端口。

## 本地插件配置

- `.claude-plugin/plugin.json` 和 `.claude-plugin/marketplace.json` 提供插件发现信息。
- `.mcp.json` 通过 `uv run --directory ${CLAUDE_PLUGIN_ROOT}` 从插件目录启动本地服务。
- [审阅 Skill](../skills/acceptance-review/SKILL.md) 说明如何让作者依据报告作出决定。

## 验证

CI 启动打包后的 stdio 服务，检查当前和旧版握手、工具发现及虚构文稿的审计结果。可在[持续集成](ci.md)查看本机复跑步骤。
