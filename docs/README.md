# 验收台文档

| 用途 | 入口 |
| --- | --- |
| 设计决策 | [ADR 0001 · 作者自选模型](adr/0001-author-directed-model-review.md) |
| 结论范围审阅 | [工作台接口与评测](scope-review.md) |
| 导入、连续审阅、模型连接、生成下一版 | [工作台手册](workbench.md) |
| 运行或构建桌面版 | [macOS](macos_desktop.md) · [Windows](windows_desktop.md) |
| 对接命令行与 MCP | [导出](export.md) · [MCP](mcp.md) · [数据结构](schema.md) |
| 开发与验收 | [持续集成](ci.md) · [工作台走查](workbench-testing.md) |

## 从代码找入口

| 要找的行为 | 入口 |
| --- | --- |
| 两版文本怎么对齐，审计报告怎么生成 | [对齐](../acceptance_desk/align.py) · [审计](../acceptance_desk/report.py) |
| 作者怎么审阅、保存、导出和生成下一稿 | [工作台代码入口](../workbench/README.md) |
| 工作台如何封装成桌面程序 | [桌面启动](../desktop/launcher.py) · [本机服务](../desktop/server.py) |
| 如何从终端或 MCP 使用审计和导出 | [审计命令](../acceptance_desk/cli.py) · [导出命令](../acceptance_desk/feedback_cli.py) · [MCP 服务](../mcp_server.py) |
| 如何复现训练、标注和评测 | [实验工具](../experiments/README.md) |
| 如何运行回归和检查安装包 | [回归测试](../tests/README.md) · [持续集成](ci.md) |

## 实验方法

- [离线模型](beta.md) · [训练](training.md) · [评测](evaluation.md)
- [标注指南](annotation_guide.md) · [用户对照实验](user_study.md)
