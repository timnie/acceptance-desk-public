# 通用二分类评测（#8 的代码准备）

`experiments/evaluate.py` 计算已定稿参考标签与系统预测之间的指标。p04 真实验证及扩充训练的配对比较已完成，见 [expanded_training.md](expanded_training.md)；p05 最终测试尚未完成。原型示例或自编标签只能用于验证代码。

## 输入

CSV 文件，UTF-8（支持 BOM），每行是一处修改，必须恰好包含以下四列（列顺序可变）：

```csv
document_id,change_id,needs_review,predicted_review
p01,c001,1,1
p01,c002,0,1
p02,c001,1,0
```

这里的行只是格式示例。`needs_review` 是人工定稿的参考答案，`predicted_review` 是待评测方案的输出；两列只填 `0` 或 `1`。不要把未训练报告中全部为 true 的 `review.needs_review` 当作参考答案。按 #16，训练工具从每条定稿五分类标签推出 `needs_review = int(label != "no_risk")`。

`document_id` 与 `change_id` 联合唯一。空表、漏填、重复编号、非法标签会拒绝计算。额外列也会拒绝，包括 `stratum`、`weight`、`inclusion_probability`，避免把分层或不等权样本的设计信息静默丢弃后计算随机样本区间。带额外字段的原始表应保留；不能只删掉这些列，就把分层样本改称随机样本。

工具不自动合并两位标注员的分歧，也不替代对齐质量检查。抽样范围和人工定稿过程需要单独记录。

### 独立评测清单（必需）

在生成各方案的预测表之前，从定稿参考答案或预先抽取的样本登记中，导出本轮应评测的全部 `(document_id, change_id)`。各个方案使用同一份清单；**不要从待检查的预测表反向生成清单**，否则预测表和清单会一起漏行。

例如上面的随机样本对应：

```json
{
  "manifest_version": "1",
  "sampling": "random",
  "items": [
    {"document_id": "p01", "change_id": "c001"},
    {"document_id": "p01", "change_id": "c002"},
    {"document_id": "p02", "change_id": "c001"}
  ]
}
```

- `random`：items 是独立等概率随机抽样后登记的全部样本 ID，包含应有的每一篇文稿。
- `census`：items 是本轮完整评测集合的所有 ID，而非当前预测表恰好包含的 ID。只有参考答案覆盖该篇的全部修改时，才能把结果称为“该篇全部修改”的统计。
- `stratified` 或其他设计：本工具拒绝。#15 的分层试标应继续交给试标工具按设计加权；不能改清单或命令行选项绕过。

清单不接收额外字段、重复 ID 或空列表。工具逐一核对联合 ID 的集合，漏行、整篇缺失、多行、相同行数但 ID 被替换都会拒绝；行顺序不影响匹配。`--sampling` 必须与清单一致。缺少清单不会计算指标。

清单只能证明预测表相对该清单没有漏项，**不能自动证明清单来自独立参考答案、抽样确实随机、标注正确或对齐没有漏检**。这些仍由实验记录保证。

p05 封存清单保留 356 条。负责人在预测前登记 1 条纯英文为范围外，另存 355 条产品评测清单。[定稿评测包](manual_handoff.md) 内的 `p05_product_full_v4.json` 已通过 `validate_dataset`。它保留完整审计及全文指纹，`rows` 和 `sources[].change_ids` 与包内 `p05_product_evaluation_manifest.json` 的 355 个原编号一致。各方案、规则基线和自检对照使用这 355 条；范围外记录无需定参考标签，裁决前一致性仍按原始 A/B 的 356 条报告。

原稿、标注、评测清单和预测表只放 Git 忽略的私有目录、仓库外私有目录或共享网盘。

## 运行

等权随机抽取的评测修改：

```bash
uv run --locked python experiments/evaluate.py data/labels/p05_predictions.csv --sampling random --manifest data/labels/p05_random_manifest.json --out data/labels/p05_metrics.json
```

完整评测集合的精确统计：

```bash
uv run --locked python experiments/evaluate.py data/labels/p05_predictions.csv --sampling census --manifest data/labels/p05_census_manifest.json
```

`--out` 可省略，结果写到 stdout；指定文件必须尚不存在，避免覆盖预测表、清单或已有结果。输入不需要论文全文，输出只包含汇总、每篇统计及清单核对信息；校验失败不会写出结果。

这两种命令是不同实验设计的示例，不能给同一份实际样本随意换模式。Python 入口同样要求清单：`evaluate_csv(path, sampling="random", manifest=manifest_path)`。旧的无清单调用需要更新；`binary_metrics()` 仍是低层计数函数，不校验样本设计或覆盖范围，不能据其输出声称完成了整体评测。

## 输出口径

- 混淆矩阵：行是真实值，列是预测值，标签顺序 `[0, 1]`，矩阵为 `[[TN, FP], [FN, TP]]`。
- 召回率：`TP / (TP + FN)`；精确率：`TP / (TP + FP)`。
- F1：`2TP / (2TP + FP + FN)`；准确率：`(TP + TN) / N`。
- 推送比例：`(TP + FP) / N`，同时报告推送条数、评测条数、参考高风险条数，以及每篇的同类指标。
- 每个指标带分子和分母。无分母时为 JSON `null`，不会把“无法计算”写成 0，也不会输出 NaN。
- `metric_version` 为 `0.2`。`coverage` 给出预期条数、实际条数、ID 集匹配结果和清单文件字节的 SHA256；不导出具体修改 ID。哈希用于追溯本轮使用的清单，不是对其来源或设计真实性的证明。
- `random` 模式对召回率、精确率、准确率及推送比例给出 95% Wilson 二项区间。17/20 的召回率为 0.85，区间约为 0.640–0.948。F1 不套用二项区间。
- `census` 模式给出该完整集合的精确计数，置信区间为 `null`；这不表示对新作者、新章节的泛化已确定。

Wilson 区间假定等权随机样本，不包含标注误差、对齐漏检、同一章节内相关性或跨作者差异。**#15 按“重点审阅/其余修改”分层的试标样本不能直接按 random 模式计算整体区间**；它仍由试标工具按抽样设计加权估计。当前工具不接收分层权重，不做阈值选择或训练，不据测试结果自动写结论。

p05 使用原始 run03 的冻结参数与阈值，分别导出“规则命中即推送”、仅规则、仅模型特征、全部特征与 AI 自检的预测表，使用同一批参考答案计算。p05 最终指标与消融结论待执行测试后报告。

## 多方案与消融对比（#8）

基线 `rules_hit` 可直接从 `prepare` 或 `merge` 生成的 v4 逐记录数据导出。每行遇到整句增删、因果升级或核心规则表中会触发审阅的词条，就将 `predicted_review` 记为 1，其余记为 0。这对应同版词表的 `rules_only` 审计中 `review.flagged` 的口径。完整模型报告也只取其中的规则与对齐特征。此基线无需拟合或选阈值；`rules_lr` 则使用仅规则特征训练的分类器及其冻结阈值。

先登记独立清单，再为同一份定稿数据导出基线：

```bash
uv run --locked python experiments/train.py rules-hit data/private/test.json --out data/labels/rules_hit.csv
```

各方案在参数、阈值冻结后导出同样四列的预测表，用同一份独立清单：

```bash
uv run --locked python experiments/compare.py --scheme rules_hit=data/labels/rules_hit.csv --scheme rules_lr=data/labels/rules_lr.csv --scheme model_lr=data/labels/model_lr.csv --scheme full_lr=data/labels/full_lr.csv --baseline rules_hit --sampling census --manifest data/labels/p05_census_manifest.json --out data/labels/p05_comparison.json
```

可以继续增加 `--scheme selfcheck_r1=...` 等方案。脚本逐一校验清单、抽样设计和参考标签；即使每张表单独合法，标签不同也拒绝比较。行序不限，按 `(document_id, change_id)` 配对。预测表和结果须保存在被忽略的私有目录。

每个方案包含原有总体和每篇指标、清单及预测文件 SHA256，另按总体/每篇给出相对 baseline 的六项计数：

- `risky_recovered`：基线漏掉、该方案找到的参考高风险。
- `risky_lost`：基线找到、该方案漏掉的参考高风险。
- `safe_newly_pushed` / `safe_no_longer_pushed`：新增/减少的参考无风险推送。
- `net_true_positive_change`：找回减去新漏检。
- `net_push_change`：所有新增推送减去减少的推送。

因此“多找回两条，又丢掉一条”不会被净增一条掩盖。计数差值不附独立样本区间；原指标继续遵守随机/完整集合规则。不能据测试集对比回头选阈值，也不能仅凭 `net_push_change < 0` 声称同召回率下减少推送。是否冻结参数、参考答案和材料是否独立仍由实验记录证明。

工具已用于 p04 验证的三方案指标、逐条配对消融及分类/对齐误差分析。p03 AI 辅助标签来源、p04 反复用于选阈值的限制随结果保留；p05 最终测试待执行，自检待完成引文映射后对照，真人用时待实测。
