# 六人用户实验工具（#19）

这是早期普通 diff 对照协议。当前 BYOK 审阅的作者试用见[开发计划](development-plan.md#4-双模型评测和作者对照)。

这里交付普通 diff 基线、交叉分配空表和配对汇总脚本。实验尚未进行，不能据示例、测试或空表填报效果。与 `user_tasks.md` 的界面可用性任务分开运行。

## 实验前固定

- A、B 为两段约 1500 字、约 25 处修改的真实材料，不使用最终测试材料 p05。每段必须有恰好 5 处双人确认的高风险，其中恰好 1 处在验收台“其余修改”中，作为隐藏探针。
- 本协议使用默认工作台的「重点 / 其余」分组，所有修改均由作者决定。run03 beta 的模型建议可在另外的作者试用中采集反馈。主持人须在冻结版本上逐一核对 5 处的位置和分组；脚本不会修改报告或自动制造一条漏检，材料不满足条件时先调整实验准备。
- 把材料版本、正文哈希、运行模式、软件提交号、5 处参考答案、隐藏探针和分组依据记录在本地 `data/private/user-study/`。冻结后，不根据实验结果改题或调阈值。
- 六人按 S01–S06 匿名编号；姓名映射不进仓库。分配表在开始招募前固定，按到场顺序发编号，不能根据表现换组。
- 四个“先用什么工具 / 先做什么材料”组合轮流，频数为 2/2/1/1。工具先后各三人，每个工具×材料组合各三次；六人无法把四个组合完全等分，A 先做四人、B 先做两人，报告中写明这个局限。
- 两种条件使用同一屏幕和相同任务：“找出你不愿意接受的修改”。两边均允许逐条口头指出行和文字，由主持人记下位置，不提示答案。主持人之后对照私有参考答案评分；不能把模型提示当真值。验收台按钮决定另行记录，不要求把全部修改决定完才结束。
- 从展示材料、开始阅读时计时，到明确提交或 12 分钟到时结束。展示前不让参与者预览；练习使用另一份虚构材料，不用正式 A/B。报告包含指出答案所用的时间；两次任务之间重置页面和进度。
- 预先采用“六人各自时间减少比例的算术平均”作为用时口径，30% 标准来自 #19；同时保留均值之比、每人的原始用时和超时数，不能事后挑有利口径。发现率比较来自同样 30 次高风险暴露（6 人×5），观察结果不足以证明泛化或非劣效。

## 准备命令

从仓库根目录执行，先创建被忽略的私有目录：

```bash
mkdir -p data/private/user-study
uv run --locked python experiments/user_study.py schedule --out data/private/user-study/records.csv
uv run --locked python experiments/user_study.py baseline data/private/user-study/A_original.txt data/private/user-study/A_revised.txt --material-id A --out data/private/user-study/A_diff.html
uv run --locked python experiments/user_study.py baseline data/private/user-study/B_original.txt data/private/user-study/B_revised.txt --material-id B --out data/private/user-study/B_diff.html
```

浏览器打开本地 HTML 即可使用普通左右 diff。它展示全文、行号及字词增删，不运行 audit、分类器或规则，不加载远程资源，不含参考标签。原文、改文和材料标题均转义，Markdown 按源码展示。正文哈希写在 HTML 注释中，便于核对验收台使用同版本文本（只统一换行）。基线页不负责计时、提交或保存参与者答案；由主持人按同一口径记录。正式实验前用虚构材料演练一次计时和记录。

## 记录字段

分配表的前四列已填，其余保持空白，不预填成 0。每人两行：

| 字段 | 记录口径 |
|---|---|
| participant_id / period / material_id / tool | 使用生成表的分配，工具为 diff / desk，不事后改组 |
| seconds | 正数；限时到记 720，保留当时答案 |
| end_reason | 提前提交记 submitted，到时记 timeout；超时不能记提前提交 |
| total_changes | 该材料完整修改总数，按冻结的审计清单核对；同一材料各次相同 |
| risky_found | 双人确认的 5 处里实际指出几处；同一处重复报告只算一次 |
| false_rejections | 实际指出但参考答案认为无风险的修改数；同样去重 |
| probe_found | 隐藏探针是否被指出，0 / 1；两种工具都记录 |
| other_opened | 验收台是否展开其余修改，0 / 1；diff 留空 |
| pushed_accepted_risky | 验收台其余 4 处已推送高风险中，被明确采用的条数；diff 留空。只根据实际决定或明确口头接受记录，不把未作答当接受 |

指出而未填写决定也算发现；接受之后又撤销，以提交时最终状态为准。`pushed_accepted_risky` 不能同时计入已指出并退回的修改；矛盾操作要主持人核对，不能让程序代填。脚本把未被指出、也未明确接受的已推送高风险另记 `pushed_unresolved_risky`，超时尤其不能把这一项混入“已推送但被接受”。原始逐条答案、计时和观察记录保存在私有目录，汇总表不能取代它们。

## 汇总

```bash
uv run --locked python experiments/user_study.py summarize data/private/user-study/records.csv --out data/private/user-study/summary.json
```

输出每人的原始记录、六个配对用时/发现数、两工具的用时均值与中位数、发现率分子分母、误报、超时、展开次数、探针发现数和已推送高风险的接受/未处理数。发现率的分母是暴露人次，同一材料被重复使用，不能把 30 个暴露当作 30 个独立题目。

`system_missed = 1` 仅说明预先安排的隐藏探针条件，**不是自然运行的系统漏检率**；自然分组的完整漏检数仍由 #8 的材料评测给出。`user_missed_pushed` 只取明确接受数。脚本不自动写“支持 / 推翻”结论，不做显著性检验；结论和样本局限由人结合原始记录撰写。

缺人、重复轮次、错配材料、空指标、NaN、越界计数或不一致的总数都会拒绝汇总。所有输出要求新文件，失败时不覆盖输入或已有结果。工具只能校验表内一致性，不能证明双人标签正确或现场执行符合方案。真实材料、记录和 HTML 均不提交仓库。
