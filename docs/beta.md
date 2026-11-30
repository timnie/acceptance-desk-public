# run03 历史模型复现

> run03 是可选的离线对照，产品的开发方向见 [ADR 0001](adr/0001-author-directed-model-review.md)。

显式启用 run03 后，修改目录提供「模型优先」。浏览器载入两版稿件后，工作台用「审阅雷达」标出建议优先审阅的修改。审阅雷达使用项目自训的 run03 冻结权重，在本机运行，筛选结果沿用原文顺序。「检查提示」按检查发现筛选，「模型优先」按模型推荐筛选，两组可以重叠。每处修改仍由作者决定。

p05 中，冻结候选找到 79/84 条需审阅修改，推送 302/355 条。beta 希望了解建议是否帮助作者安排审阅顺序，尤其要记录误推送和本想审阅却漏掉的修改。[p05 测试结果](https://github.com/timnie/acceptance-desk/issues/8#issuecomment-7003043112)

## 准备和启动

维护者使用原始冻结模型目录下的 `rules/`。模型与定稿材料沿用项目私有交接目录。导出器先核对原始模型和元数据的 SHA-256，再将标准化系数、逻辑回归系数和冻结阈值导出为数值 JSON。首次在新机器运行时，uv 按仓库锁文件准备工作台环境。

```bash
mkdir -p data/private/beta
uv run --locked --group dev python -m experiments.export_run03_beta \
  /path/to/run03-original-frozen-models-20261116/rules \
  --out data/private/beta/run03.json
```

已有私有 beta 包时可以使用包内的 `data/private/beta/run03.json`，从解压后的项目目录直接运行：

```bash
ACCEPTANCE_DESK_BETA_MODEL="$PWD/data/private/beta/run03.json" \
NICEGUI_STORAGE_PATH="$PWD/data/private/beta/storage" \
uv run --locked --no-dev --extra web python -m workbench
```

打开 `http://127.0.0.1:8780`，点击「长文示例」，再点左侧「模型优先」。窄屏先点「修改目录」。beta 的规则分类器只需 Python 标准库，运行时读取 JSON。NLI 和句向量仍是原有的可选审计能力。模型文件路径或格式错误会在启动时报告。如果单篇稿件的审计词表与模型不匹配，工作台提示原因并提供现有审阅流程。退出 beta 时用平常的工作台启动命令。

用当前源码构建的 macOS 应用也可从终端启动，并通过 `ACCEPTANCE_DESK_BETA_MODEL` 指向核验过的冻结文件。桌面入口检查文件的 SHA-256。

## 历史 Beta 试用步骤

1. 先用「长文示例」熟悉流程。可以在导入页点「新手教程」，也可以从工作台的「更多」重新打开教程。切换「模型优先」和「全部」，对照两组中不同的修改，看看检查提示是否符合原文。
2. 各做一次「采用改稿」「保留原稿」「自行编辑」，写一条修改意见。用「导出 → 下载进度文件」保存决定。在导入页放入原来的两版文稿，展开「进度与恢复」，选择下载的 `.json` 文件，再点「恢复审阅」。如果已经打开了同一对文稿，可直接用「更多 → 恢复进度」。打开实际下载的合并稿和审阅记录，核对做过的修改。
3. 使用一份已授权的真实章节重复核心路径。记录设备、浏览器、代码提交、是否启用 beta、审阅用时、哪处建议有帮助、哪处误推送或漏掉，以及遇到的具体操作问题。素材和用户记录放私有目录。
4. 手机试用按 [真实章节试用](user_tasks.md#真实章节试用) 启动局域网实例。局域网试用时文件会发到运行工作台的主机，保存位置以该主机的 beta 存储目录为准。试用结束后关闭实例。

正式的 [六人对照](user_study.md) 继续按已有协议登记工具配置、材料和顺序。beta 试用反馈可用于决定后续产品接入范围。
