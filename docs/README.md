# 验收台文档

| 用途 | 入口 |
| --- | --- |
| 当前开发方向 | [ADR 0001 · 采用作者自选模型，按作者意图审阅论证变化](adr/0001-author-directed-model-review.md) |
| 开发计划与分工 | [分阶段开发计划](development-plan.md) |
| 结论范围审阅 | [工作台接口与评测](scope-review.md) |
| 重新开工前的项目体检 | [11 月 23 日体检与整理](code-health-2026-11-23.md) |
| 导入、连续审阅、模型连接、生成下一版 | [工作台手册](workbench.md) |
| 运行或构建桌面版 | [macOS](macos_desktop.md) |
| 对接命令行与 MCP | [导出](export.md) · [MCP](mcp.md) · [数据结构](schema.md) |
| 开发与验收 | [持续集成](ci.md) · [工作台走查](workbench-testing.md) · [作者试用任务](user_tasks.md) |

## 从代码找入口

| 要找的行为 | 入口 |
| --- | --- |
| 两版文本怎么对齐，审计报告怎么生成 | [对齐](../acceptance_desk/align.py) · [审计](../acceptance_desk/report.py) |
| 作者怎么审阅、保存、导出和生成下一稿 | [工作台代码入口](../workbench/README.md) |
| 工作台如何封装成桌面程序 | [桌面启动](../desktop/launcher.py) · [本机服务](../desktop/server.py) |
| 如何从终端或 MCP 使用审计和导出 | [审计命令](../acceptance_desk/cli.py) · [导出命令](../acceptance_desk/feedback_cli.py) · [MCP 服务](../mcp_server.py) |
| 如何复现训练、标注和评测 | [实验工具](../experiments/README.md) |
| 如何运行回归和检查安装包 | [回归测试](../tests/README.md) · [持续集成](ci.md) |

## 历史资料

- [旧方向进度快照](project_status.md) · [开发交接](handoff.md) · [历史人工交接](manual_handoff.md) · [开题材料](proposal.md)
- [run03 复现](beta.md) · [数据划分](data_split.md) · [训练](training.md) · [评测](evaluation.md)
- [标注指南](annotation_guide.md) · [六人普通 diff 对照协议](user_study.md) · [11 月 21 日代码体检](code_health_2026-11-21.md)
