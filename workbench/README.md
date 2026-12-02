# 工作台代码入口

运行 `uv run --locked --extra web python -m workbench`。使用说明见[工作台手册](../docs/workbench.md)。

| 要找的行为 | 从这里读 |
| --- | --- |
| 页面启动、浏览器与桌面共用入口、切换审阅轮次 | [app.py](app.py) |
| 导入两版稿件、载入示例、恢复审阅进度 | [import_page.py](import_page.py) · [sample_documents.py](sample_documents.py) |
| 审阅交互、选择改动、快捷键 | [review_page.py](review_page.py) |
| 正文、页边批注、并排对校 | [document_pane.py](document_pane.py) · [view.py](view.py) |
| 作者决定、撤销和重做、保存进度 | [session.py](session.py) · [saving.py](saving.py) · [review_ui/state.py](../review_ui/state.py) |
| 合并预览与下载 | [export_dialogs.py](export_dialogs.py) · [acceptance_desk/export.py](../acceptance_desk/export.py) |
| 作者确认发送、生成下一稿、处理候选稿 | [model_dialogs.py](model_dialogs.py) · [next_round.py](next_round.py) · [model_connection.py](model_connection.py) |

`app.py` 负责打开页面和管理当前会话。导入页与审阅页通过 `Session` 读写审阅状态。纯文本审计和合并在 [acceptance_desk](../acceptance_desk/) 内实现，命令行和工作台共用同一套规则。浏览器生成文件在 [assets/prose](assets/prose/)，可编辑源码在 [browser](browser/)。
