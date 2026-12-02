# 训练与冻结阈值的实验工具

`experiments/train.py` 提供 `prepare`、`merge`、`fit`、`predict` 和 `rules-hit`。二分类训练目标按 `label != no_risk` 从五分类标签推导。同一原稿的所有改稿轮次归入同一个数据集。训练、验证和独立测试应按篇目隔离。

## 准备数据

对每份原始审计报告提供一个完整的内容标签 CSV，恰有 `change_id,label` 两列，`label` 为五分类代码之一。必须覆盖报告中的所有原始修改。训练目标由脚本按 `label != no_risk` 推出，五分类原值随数据保存，只作解释、不进特征；数据里的目标与标签对不上就拒绝。文风细分标签和单独填写的 `needs_review` 列都不能当训练标签。数据版本与模型元数据均为 4，旧的 `change_id,needs_review` 标签文件和 1–3 版数据须重新准备（见下文“旧数据与模型”）。

```bash
uv run --locked python experiments/train.py prepare data/labels/p02_report.json data/labels/p02_content_labels.csv --original data/raw/p02.txt --revised data/revised/p02_r01.txt --document-id p02_r01 --source-document-id p02 --protocol-id content_protocol_final --out data/private/p02_features.json
```

规则特征包括 `attribution_added`（新增归因，词表 0.2 起）。词表 0.2 以前的报告没有这个字段，按 0 编码；只有报告记录的词表版本确实没有这一类时才允许缺，`fit`、`merge` 拒绝混用不同词表版本的数据，所以“没测”与“测了是 0”不会混进同一次训练。

`--original`、`--revised` 必填，读取时统一 BOM 和换行，核对报告的内容哈希、编号、全部修改及位置；漏条或与当前对齐不一致的历史报告拒绝准备。full 双侧记录必须有 NLI 和相似度，单侧缺失单独编码。所有特征都检查结构、有限值、计数、对齐指示值、长度关系、概率范围及概率和、模型版本。

输出 `dataset_version=4`，只含数值特征、五分类原值、推出的目标、版本、来源指纹和编号，不含论文句子；仍按私有实验数据保存。`sources` 逐篇登记原稿/改稿内容指纹、源文件指纹、报告与标签指纹，数据行必须与之对应。`source_document_id` 必须对同一篇原稿的所有轮次保持一致；隔离同时检查来源编号和原稿指纹，换编号不能绕过。同源但内容略有不同的原稿不能只靠精确哈希识别，来源编号仍需如实登记，脚本也不能证明人工标签正确。

每篇来源还登记完整 `change_ids`，读取和合并均拒绝漏行、额外行。多篇数据通过命令合并，保留完整逐篇来源及直接输入文件指纹，拒绝重复文稿、同一轮原改稿别名、口径或版本冲突：

```bash
uv run --locked python experiments/train.py merge data/private/p02_features.json data/private/p03_features.json --out data/private/train.json
```

数据准备、合并和预测均先验证/序列化，再独占创建新文件；路径冲突或写入失败撤回本批新文件，已有数据及链接目标不覆盖。

## 训练和选阈值

```bash
uv run --locked python experiments/train.py fit --train data/private/train.json --validation data/private/validation.json --feature-set rules --min-recall 0.85 --out-dir data/private/model_rules_run01
```

- `--feature-set` 显式选择 `rules` / `models` / `all`；模型特征只接受 `full` 报告，不把规则回退当成模型输出。单侧记录的模型特征缺失单独编码。
- 逻辑回归使用 `class_weight=balanced`；标准化只拟合训练集。原稿篇目在训练和验证之间必须隔离；口径、词表和使用到的模型版本须一致。
- `--logistic-c` 默认为 1，保持首轮行为；只接受有限正数，值越小约束越强。`--logistic-c 0.1` 可复现后续实验的约束强度。配置应在训练集内部选择，验证集用于选阈值，不能根据最终测试结果调参。估计器名称、C 和固定训练参数随模型元数据一起冻结；已有 v4 模型仍可读取。
- `--min-recall` 必须显式指定，上面的 0.85 只是已有计划目标。阈值在验证集上选：满足该目标的最高概率阈值，即尽量少推送；同概率条目不拆开。验证集没有正类时拒绝选阈值。
- 输出新目录中的 `classifier.joblib` 和 `metadata.json`，`artifact_version=4`，包含目标定义、冻结阈值、特征顺序、训练/验证指纹、篇目编号、已见原稿内容指纹和验证集计数。不把参与选阈值的验证指标写成最终测试效果；不默认套随机样本置信区间。

## 冻结后预测

```bash
uv run --locked python experiments/train.py predict data/private/test.json --model-dir data/private/model_rules_run01 --out data/private/predictions_rules.csv
```

预测拒绝训练或选阈值时已见过的篇目，检查口径、特征版本、模型文件指纹和冻结元数据，输出可交给 `evaluate.py` / `compare.py` 的四列表。它不读取其他候选模型、不重新选阈值，也不接入工作台排序。只加载本项目生成、来源可信的本地 joblib 文件。

## 旧数据与模型

版本 1–3 的数据与模型都不能直接训练或预测：1 缺原稿身份信息，2 用的是单独填写的 `needs_review` 标签，3 缺 `attribution_added` 特征。用原始报告、五分类标签和对应全文执行新版 `prepare`，再用 `merge` 合并，重新训练并冻结 v4 模型；原文件保留。不要只改版本号或手补哈希。与当前对齐不符的归档报告需用对应工具版本核对，不能静默重排或重标真实答案。

## 不依赖真实材料的完整演练

```bash
uv run --locked python experiments/rehearse.py --out-dir /tmp/acceptance-rehearsal-new --model-features fixture
uv run --locked --extra models python experiments/rehearse.py --out-dir /tmp/acceptance-rehearsal-local-new --model-features local --model-cache .model-cache
```

两者都只使用脚本内编写的虚构材料和逐条已知答案。fixture 明确使用编写的 NLI/相似度替身，模型版本名带 `fixture-not-a-real`，不冒充真实输出；local 只加载已有本地权重，不下载，不退回规则。每次使用新目录，失败清理本次新目录，已有目录拒绝使用。

演练贯通 prepare → 多篇 merge → rules/models/all 训练 → 验证集冻结阈值 → 独立篇目预测 → evaluate → compare。比较使用同一份逐条参考答案，以规则命中即推送（`rules_hit`）为基线。独立清单在预测前登记；预测前后核对模型和元数据没有变化。`rehearsal.json` 记录演练配置、输入/模型/输出指纹，并标明 `not_effect_evidence=true`。0.85 仅为演练参数，虚构样例上的指标不作为论文效果，也不替 #16/#17 作决定。CI 执行 fixture 模式；本地模型测试另执行 local 模式。
