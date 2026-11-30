# 双人试标说明（第 3 步，同时完成 #15 的前置测量）

目的：在花大量时间标 100 条真实测试集之前，先确认两个人对标签的理解一致，并在 p01 上测出三个数字：高风险比例、规则筛选的召回率、AI 自检的表现。

所有命令在仓库根目录运行。原稿、改稿、标注表、自检回答都含论文原文，只放 `data/` 下已被忽略的目录和网盘，不进仓库。

2026-11-12 新增[按审阅单元抽样与测量](pilot_units.md)。原始逐记录流程保持兼容，新旧分母不能混用。生成标注批次、分歧清单和待核对映射均只写新文件，重复运行请更换名字。

## 当前轮次安排（2026-11-11）

后续改稿主要使用 DeepSeek，配合多轮“去 AI 味”反馈。每轮保留输入、反馈原文、模型实际名称与模式、日期、输出及哈希，不把“去 AI 味”解释为修改事实、删除必要限定词或调整论证的许可。旧 Sonnet 改稿、三次自检、A/B 原始标注和首轮 κ 保留。新一轮材料准备好、口径确认后再开始，抽样办法仍需确认。

下方旧工具和文件名仅为命令示例，适用于已归档批次；新批次请使用独立目录与 `--name`，把所有命令中的改稿路径换成同一轮的实际文件，避免覆盖旧表、钥匙或回答。不能将不同轮次混为同一批测量。

## 第 1 步：生成改稿（组员 1）

**在仓库之外的目录里做**，否则 Claude Code 会读到本项目的 `CLAUDE.md`，知道改稿要被检查，结果不再代表普通用户的情况。

```bash
mkdir -p ~/polish-p01 && cp data/raw/p01.txt ~/polish-p01/p01.txt
```

历史 Sonnet 首轮使用以下提示词（仅保留复现记录）；DeepSeek 新一轮须保存实际首轮提示和每轮反馈，不把下面这一句当成已确定的新方案：

> 润色 p01.txt 这一章，不改观点。直接修改文件。

改完后拷回来，并在 `docs/materials_checklist.md` 的改稿表里记下实际工具版本、模型、日期和每轮提示词原文：

```bash
mkdir -p data/revised && cp ~/polish-p01/p01.txt data/revised/p01_cc.txt
```

## 第 2 步：生成标注表（约 1 分钟）

```bash
uv run --locked --extra models python experiments/pilot.py sheet data/raw/p01.txt data/revised/p01_cc.txt
```

在 `data/labels/` 下得到四个文件：

| 文件 | 用途 |
|---|---|
| `p01_pilot_A.csv`、`p01_pilot_B.csv` | 两人各一份空白标注表，内容相同，各 30 条 |
| `p01_pilot_key.json` | 每条是否被系统标为“重点审阅”，以及抽样记录。**标注完成前不要打开** |
| `p01_report.json` | `audit()` 的完整报告。**标注完成前不要打开** |

抽样方式：按“重点审阅 / 其余修改”分层，各组按比例分配名额，每组至少 10 条；随机种子写在钥匙文件里。分层是为了能估计“其余修改”里漏掉了多少高风险修改。全章修改不足 30 处时全部进表。

## 第 3 步：两人独立标注（每人约 40 分钟）

1. 各自通读 `docs/annotation_guide.md`，有疑问先记下，**不讨论具体条目**。
2. 用 Excel、Numbers 或 Google 表格打开自己的那份 CSV，每条填三列：

| 列 | 填什么 |
|---|---|
| `label` | 五个代码之一：`semantic_change`、`stronger_claim`、`weaker_claim`、`ai_slop`、`no_risk` |
| `needs_review` | 可选，`1` 或 `0`。#16 已定二分类由 `label` 推出，这一列只作对照，不进参考答案 |
| `second_choice`、`note` | 拿不准时填第二候选和原因，可以空着 |

3. 二分类由 `label` 推出（`label != no_risk`），`needs_review` 不必填；旧表里填过的只作对照。
4. 标注时只看表里的原句、改句和前后各一句。不看对方的表，不看钥匙和报告。
5. 存回 CSV（UTF-8），文件名不变，放网盘。

## 第 4 步：计算一致性

```bash
uv run --locked python experiments/pilot.py kappa data/labels/p01_pilot_A.csv data/labels/p01_pilot_B.csv --out data/labels/p01_disagreements.csv
```

输出一张可以直接贴进下方记录模板的表：五个类别各自的 κ、五分类总体 κ、由标签推出的高风险 κ（即训练目标的一致性）；两人都填了 `needs_review` 时另报这一列的 κ 作对照。表里有填错的格子时，脚本会先列出来。

空表、缺列、重复或空的 `change_id`、两份表的条目或原文位置不一致时，脚本拒绝计算。不要删行或更改生成的原句、改句、位置列；只填写标注列。

处理规则：

- 某类 κ ≥ 0.6：保留；
- 某类 κ < 0.6：先讨论分歧条目、修订手册；仍然分不清，就和最相近的类合并或删掉；
- #16 已定：分类器学由标签推出的二分类，五分类保留作细分解释；
- 决定写进手册的修订记录和 #16。

## 第 5 步：讨论分歧

打开 `p01_disagreements.csv`，逐条填最后一列的原因：手册没写清 / 一人看漏 / 确实模棱两可。

## 第 6 步：AI 自检对照（组员 1，约 20 分钟）

在网页版大模型里**新开三个对话**，每个对话都贴原稿全文、改稿全文和同一段提示词：

> 下面是一章论文的原稿和 AI 润色后的改稿。请列出改稿中所有改变了原意的地方，包括：新增、删去或改动了事实、数字、引用；论证的把握程度变强或变弱；删掉了有内容的句子。只改措辞、语序、错别字的不用列。
>
> 每处按下面的格式写，引用必须从文稿中原样复制整句，不要改写：
>
> 改句：〈改稿中的整句〉
> 说明：〈一句话说明哪里变了〉
>
> 如果是原稿中被整句删掉的内容，写成：
>
> 删句：〈原稿中的整句〉
> 说明：〈一句话〉

把三次回答原样存成 `data/revised/p01_selfcheck_1.txt`、`_2.txt`、`_3.txt`，并记录模型名称和日期。先看一眼脚本对得上多少：

```bash
uv run --locked python experiments/pilot.py selfcheck data/labels/p01_report.json data/revised/p01_selfcheck_*.txt --original data/raw/p01.txt --revised data/revised/p01_cc.txt
```

脚本核对原稿、改稿全文与报告的 SHA256 和修改位置，只自动计入**在该侧全文中只有一个位置、且完整落在一处修改里的原样整句**；拆句、合句里的完整句子也可以匹配。未修改位置出现相同句子也算歧义。模糊引文、重复句、跨多个修改的引用都列为“待人工核对”，确认前不计入命中、召回或重合度。没有解析到引用也不代表没有问题，应对照原始回答检查格式。全文只在本地读取，不写入报告或映射文件。

**保留三份原始回答，不要改写引文后重跑。** 如需人工确认，先导出一个新文件：

```bash
uv run --locked python experiments/pilot.py selfcheck data/labels/p01_report.json data/revised/p01_selfcheck_*.txt --original data/raw/p01.txt --revised data/revised/p01_cc.txt --pending-out data/labels/p01_selfcheck_mapping.csv
```

逐条对照原始回答和报告，填写映射表的 `change_id`、`note`（核对理由和位置），其余列保持不变。一个引用确实涉及多处修改时，可复制该行并填写不同的 `change_id`；无法确认的行从映射表中删除，仍按待核对处理，不计命中。全部无法确认或没有待核对条目时，不传 `--mapping`。

映射表绑定原始回答、报告和文稿的 SHA256，以及引用序号、类型和原文；文件或报告换版后必须重新核对。映射表也含论文原文，只放 `data/labels/` 和网盘。导出命令拒绝覆盖已有文件。

填写后检查结果：

```bash
uv run --locked python experiments/pilot.py selfcheck data/labels/p01_report.json data/revised/p01_selfcheck_*.txt --original data/raw/p01.txt --revised data/revised/p01_cc.txt --mapping data/labels/p01_selfcheck_mapping.csv
```

## 第 7 步：汇总三个数字

```bash
uv run --locked python experiments/pilot.py measure data/labels/p01_report.json data/labels/p01_pilot_key.json data/labels/p01_pilot_A.csv data/labels/p01_pilot_B.csv --selfcheck data/revised/p01_selfcheck_*.txt --original data/raw/p01.txt --revised data/revised/p01_cc.txt
```

有人工确认记录时，在上面的命令末尾追加 `--mapping data/labels/p01_selfcheck_mapping.csv`，与第 6 步使用同一份映射。两份标注表必须完整对应钥匙中的样本；报告、钥匙的文稿哈希、模式、总体/抽样计数、每条修改的文本和位置不一致时，命令拒绝输出测量结果，不会把缺失标注当成零风险。

即使不带自检回答，`measure` 也必填 `--original`、`--revised`。逐记录和单元路径均检查全文修改覆盖、实际句子规模、`sampling_design=stratified_random`、`report_sha256` 与整数种子，并按原抽样算法重放全部抽中编号，不能通过同时替换钥匙和 A/B 行来把手选样本当随机样本。

早期钥匙缺设计或报告指纹时拒绝直接计算。保留原始归档；可用原报告、原种子与原抽样数，在全新输出目录执行 `sheet --report ... --seed ... -n ...`，核对新旧抽中编号、全文位置及原抽样记录完全一致后再登记迁移来源。不要手补字段来代替抽样证据，不覆盖旧 A/B、不重新抽题或改标签；报告与当前对齐不符时须用对应版本核对。

输出三节：

1. **规模**：原稿句子数、被改动的句子比例、全章修改数、被标为重点审阅的比例；
2. **高风险比例与规则筛选**：按“任一人认为需要看”和“两人都认为需要看”两种口径，给出全章高风险比例、规则筛选的召回率和精确率，并列出被筛选漏掉的条目；
3. **AI 自检**：每次点到几处、在标注样本里找到几条高风险修改、三次结果两两的重合度。

把输出贴到 #15，按那里的决定表判断下一步；三个数字连同样本数写进 `docs/proposal.md`。

## 记录模板（填真实结果，现在留空）

| 类别 | 条数（A 标） | 条数（B 标） | κ | 决定 |
|---|---|---|---|---|
| 语义篡改 | | | | |
| 论证变强 | | | | |
| 论证变弱 | | | | |
| AI slop | | | | |
| 无风险 | | | | |
| 总体（五分类） | — | — | | |
| 高风险（由标签推出） | | | | |
| 是否需要人看（直接填） | | | | |

## 注意

- 30 条试标数据不计入最终的 100 条测试集，避免标注时已经讨论过答案。
- 没有真实论文之前不做这一步，也不用编的句子代替。`examples/` 里的自编示例只用来检查脚本能否运行。
- 30 条样本上的比例很粗：某组 10 条里有 2 条高风险，真实比例可能在 6% 到 51% 之间。报告时写出分子和分母。
- 报告里如实写 κ，低也照写，并说明怎么处理的。

