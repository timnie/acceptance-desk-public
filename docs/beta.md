# run03 历史模型复现

> run03 是可选的离线对照，产品的开发方向见 [ADR 0001](adr/0001-author-directed-model-review.md)。

显式启用 run03 后，修改目录提供「模型优先」。浏览器载入两版稿件后，工作台用「审阅雷达」标出建议优先审阅的修改。审阅雷达使用项目自训的 run03 冻结权重，在本机运行，筛选结果沿用原文顺序。「检查提示」按检查发现筛选，「模型优先」按模型推荐筛选，两组可以重叠。每处修改仍由作者决定。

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

用虚构样稿复验审阅、恢复进度与导出时，参见[工作台验收](workbench-testing.md)。
