# 项目交接

## 构建 10 · 原生验收与当前边界 · 2026-11-23

构建 10 预览来自 `7ccb14f`，在 [PR #85](https://github.com/timnie/acceptance-desk/pull/85)，基于整合 [PR #84](https://github.com/timnie/acceptance-desk/pull/84)。GitHub Releases 仍提供构建 8。构建 10 的正式签名、公证和下载件双击验收待配置 Developer ID 后完成。

### 已验证

- 从签名验证通过的 DMG 安装构建 10。Mac 上只留一个常用安装位置，关闭旧预览，连续两次打开安装件仍是同一应用进程。桌面启动器以存档路径持锁，调试时给不同副本指定不同存档路径可产生多个进程。
- 使用作者授权的样稿与真实 `DeepSeek · deepseek-flash` 走通生成链路。首轮规则对齐得到 9 处修改。选择两条学术修订参考并提交 1 条局部意见。保存后的第 2 轮只有 1 处改动，逐字符比较确认只有指定片段替换，正文其余部分完全一致。
- 在并排对校从目录第 9 处切回第 1 处，核对双侧文字。第一轮历史能展开原发指引和执行说明。第 2 轮选择「采用改稿」，退出并重开，从「继续上次审阅」恢复 1/1 处裁决。稿件、原生快照和候选稿仅保留于作者本机验收记录。
- 同一 UDZO 压缩方式，DMG 从 39,849,272 降到 33,795,016 字节。源码差异在 [桌面构建配置](../desktop/workbench.spec)。实际包内的 Plotly、Mermaid、ECharts、AG Grid、JSON Editor 和 Scene 六个前端资源目录合计减少约 12.6 MiB，保留 NiceGUI 初始化需要的目录。CodeMirror 资源逐字节占用一致。旧版与新版都已排除 Torch 和 Transformers。构建 10 在同一长文会话中四次短时采样均为 281 MB，无法据此确认稳定的运行内存下降。

### 下一条待接通的链路

- 「生成新稿」已使用 DeepSeek，同时支持查看本轮发送的学术参考。普通审阅目录已支持原文定位，轮次历史已支持恢复作者裁决。
- 结论范围审阅的 [请求和双侧引文校验](scope-review.md) 已有核心实现。当前工作台没有调用 `run_scope_review()` 或 `relink_evidence()` 的界面路径，模型发现到两版引文的跳转、跨轮匹配和提示重新判断仍待接入。
- 下一步用独立审阅请求接通一个真实案例。用模型返回的一条已校验双侧引文跳回正文，再修改证据进入下一轮，并验证上一轮判断被标为需要复核。[开发计划](development-plan.md) · [真实链路 Issue #9](https://github.com/timnie/acceptance-desk/issues/9)

## 暂停检查点 · 2026-11-22

按 pstack 的暂停流程停在产品方案重审处。代码检查点为 `ba700d7`，在 [PR #81](https://github.com/timnie/acceptance-desk/pull/81)，依次基于 [#80](https://github.com/timnie/acceptance-desk/pull/80)、[#79](https://github.com/timnie/acceptance-desk/pull/79) 和 [#76](https://github.com/timnie/acceptance-desk/pull/76)。这批改动仍在待合并分支，首页仍指向 Beta 8。暂停期间保留当前 PR 和真实验收材料。

### 已保留的改动

- 导入页可查看审阅雷达状态。工作台标题旁为灰色「审阅雷达」和问号。逐句模型全命中时，目录用「出处待核对」显示两版全文之间真实的出处写法差异；同一出处的搬移不标为变化。这组规则的覆盖范围是出处，论证风险仍由作者核对。
- CLI 和 API 共用修订请求。作者可以在发送前编辑本次指令、恢复默认、查看完整请求。生成以作者合并稿为底稿，候选稿仍验证已确认裁决。局部修订中，正文块数量一致时保留作者的空行布局。
- 独立「跨段审阅」已撤下。试验对新一对真实稿返回 17 条提示，35 条引文可逐字定位；作者认为处理起来仍然冗杂。严格复核还发现一条把原稿已有的范围限定误报成变化。定位成功只能证明引文存在，无法证明模型解释成立。

### 已核验与欠账

- 真实第二对稿 2,431 / 1,561 字。逐句雷达命中 88/88，全文出处规则给出 6 处核对项。通过真实 DeepSeek Flash 跑了隔离副本的模型调用、意见保存和恢复、导出、候选稿接续。模型插入空行时旧校对显示 53 处文字变化；用当前空行规则对同一真实回复复算，得到 1 处文字变化。
- 当前代码本机 1,038 项通过、9 项跳过，PR 上 Python 3.10 和 3.12 CI 均成功。浏览器以本机模拟 API 走通编辑指令、预览、核对实际请求、接续第二轮。原生打包启动并恢复到 88 条真实记录已经确认。最后这一版的真实 API 全程原生点击仍缺完整证据，实际 CLI 登录与调用也需单独记录。
- 本机旧 App 和预览 ZIP 已移到废纸篓，可恢复。当前只有一个已安装的新版 App。快照、私有稿件和验收输出在本机交接会话的「跨段审阅验收」目录里，稿件与凭据均不进入仓库。

### 恢复时的第一个决定

先用同一对真实稿人工写出三条审稿人最需要决定的问题，附双侧证据及期望处置。用现有目录交付这三条问题，观察作者能否直接作决定。以发现重要问题、人工要读的条目数、证据是否支持结论和用时比较。对齐质量仍不足时，应先明确哪个作者动作被阻断，再决定改排序、改证据呈现或暂缓模型辅助；暂不重开独立跨段面板，也不调整已冻结的 p05 权重。原生真实账号点击和 CLI 证据继续记在 [#9](https://github.com/timnie/acceptance-desk/issues/9)，用户对照数据记在 [#19](https://github.com/timnie/acceptance-desk/issues/19)。

## 当前桌面试用 · 2026-11-22

- GitHub 首页下载 Apple 芯片 Beta 8，发布标签为 `macos-beta-20261121-original-guide`，源码提交为 `e52e681`。整合分支见 [PR #76](https://github.com/timnie/acceptance-desk/pull/76)，教程、全文对照和重命名修复见 [PR #79](https://github.com/timnie/acceptance-desk/pull/79)。
- 本机前端开发通过独立工作树进行。宿主机的历史交付与恢复入口记录在 Codex 11 月 22 日交接会话的「本机存档索引」。保留原始试用存档，自动化和外部调用使用虚构稿。
- 真实试用中，本地对齐得到 40 条未配对新增和 20 条未配对删除。冻结 run03 对全部记录超过阈值。先改进段落级对应与证据，再比较有限样本上的审阅发现率、需人工检查的数量与证据定位。评测沿用独立材料，已有 p05 结果保持冻结。
- BYOK 目前执行修订任务。选择模型只改变后续发送目标，确认发送后返回候选稿，开始下一轮才进入对照。语义审阅建议另用独立、带出处的任务评测。真实作者审阅和导出核对见 [#9](https://github.com/timnie/acceptance-desk/issues/9)，用户对照实验见 [#19](https://github.com/timnie/acceptance-desk/issues/19)。



## 历史交接：接口 v0.1 → #6 原型实现

本文保留原型阶段的分支、验收和实验设想。现行工作从主分支开始，进度和分工见 [项目进度](project_status.md)，评测材料见 [人工交接](manual_handoff.md)。

- 交出方：接口与标注规范会话（分支 `contracts-v01`）
- 接收方：模型与测试脚本会话，负责实现 #6（对齐与特征提取）原型
- 分工：#6 原型由 timnie 推进。Issue 分配是协作安排，实现会话直接开工；个人报告的贡献日后按实际提交整理。
- 依据文档：`docs/schema.md` v0.1（接口）、`acceptance_desk/resources/lexicon.toml` v0.1（词表）、`docs/annotation_guide.md` v0.1（标签定义）。三份文件与本文件有冲突时，以 `schema.md` 为准，并在 PR 里提出。

## 0. 获取本分支提交号

```bash
git fetch origin
git rev-parse origin/contracts-v01                     # 分支最新提交
git log -1 --format='%H %s' origin/contracts-v01 -- docs/schema.md   # 接口文件最后一次改动
gh pr list --head contracts-v01 --json number,headRefOid,url   # PR 号与 head 提交
git diff --stat origin/step1-models...origin/contracts-v01      # 本阶段改动范围（应为 4 个文件）
```

实现分支从 `contracts-v01` 的这个提交拉出。在实现 PR 的描述里写明所依据的提交号。

## 1. 本阶段范围

做：
- 文本规范化、断句；
- 段落与句子对齐；
- 词表加载与匹配、规则特征；
- 模型特征封装（复用 `experiments/step1_smoke_test.py` 的加载方式）；
- 候选原因、`audit()`、报告自检函数、pytest 测试。

不做：
- 分类器训练，`classification` 固定输出 `untrained`；
- 审阅页、MCP；
- 读取真实论文；
- 改动 `schema.md` 的字段。确需改字段时，先在 PR 或 Issue 里提出。

## 2. 实现约定

以下汇总接口会话与模型会话只读审阅的结论。

1. **位置**：全文字符偏移，半开区间 `[start, end)`，基于 `\r\n`、`\r` 统一为 `\n` 之后的全文。
   - 每侧必须满足 `全文[start:end] == text`，严格复原原句和改句；
   - 新增、删除时空侧为零宽区间（schema §2.4）。
2. **双向 NLI**：保留 `forward`（原→改）和 `backward`（改→原）。
   - 标签按 `config.id2label` 的名字取值，输出键为小写；
   - 单条推理即可，批量推理不是本阶段要求。
3. **断句**（schema §2.2）：
   - `。！？` 及半角 `!?` 是主要边界，连续标点合并；
   - 右引号和右括号并入前一句；未闭合的括号内不断句；
   - 分号不断句；省略号本身不断句；半角 `.` 永不断句；段内 `\n` 断句；
   - 必须保证小数、引用（`[3]`、`（张三，2020）`）和模板词条不被切开。
4. **重复句按位置处理**：句子位置从切分过程直接得到，**禁止**用 `str.find` 或 `str.index` 回查。同一句出现多次时，各自对齐。
5. **对齐算法**（满足 §4 的验收用例即可，建议做法如下）：
   - 先在段落层面用 `difflib.SequenceMatcher` 锚定完全相同的段落，再在其余部分做句子层面的对齐；
   - 句子层面把非 `equal` 区段交给动态规划：可选 `1-1`、`1-2`、`2-1`、`0-1`、`1-0`；
   - 一对句子的得分为 `SequenceMatcher(None, a, b, autojunk=False).ratio()`，得分低于 `PAIR_MIN_RATIO = 0.5` 的配对不允许，新增和删除得 0 分；
   - 目标是总分最大，同分时优先选合并次数少的方案。
   - 该常数是未调优的初始值，放在模块常量里。
   - 用 difflib 实测的参考值：
     - 示例 c001、c002、c004、c005 的 1-1 得分分别为 0.735、0.880、0.698、0.889；
     - c002 若改成 1-2，合并后得分为 0.449，低于阈值，不会被选中；
     - 用例 A8 的 1-2 得分为 0.829，而它的两个 1-1 候选分别为 0.645 和 0.516。
6. **词表打包**：
   - （已在 alignment-features 完成）由实现会话执行 `git mv data/lexicon.toml acceptance_desk/resources/lexicon.toml`，并同步更新 `schema.md`、`annotation_guide.md` 和词表头部注释中的路径；
   - 用 `importlib.resources.files("acceptance_desk").joinpath("resources/lexicon.toml")` 读取，`audit(lexicon_path=...)` 可以覆盖默认路径；
   - hatch 的 wheel 配置已包含整个 `acceptance_desk/` 目录。验收方法：`uv build` 之后，`unzip -l dist/*.whl | grep lexicon.toml` 能看到该文件。
7. **Python 版本**：`requires-python = ">=3.10"` 保持不变。在 `pyproject.toml` 的 `dependencies` 中加入 `"tomli>=1.1; python_version < '3.11'"`，代码写法：
   ```python
   import sys
   if sys.version_info >= (3, 11):
       import tomllib
   else:
       import tomli as tomllib
   ```
8. **模型加载**：
   - 默认目录为 `.model-cache/`，可用 `model_cache` 参数或环境变量 `ACCEPTANCE_DESK_MODEL_CACHE` 覆盖；
   - 只从本地加载，NLI 的权重用 `torch.load(weights_only=True)` 读取；
   - `mode="auto"` 时，`import torch` 失败或权重缺失都退回 `rules_only`，不抛异常；
   - `run.models` 中的 revision 使用 `step1_models.md` 记录的固定版本。
9. **未训练阶段的审阅字段**（schema §6）：
   - `review.flagged = len(reasons) > 0`，`review.needs_review = true`，`review.basis = "untrained"`；
   - 所有 `decision.status = "pending"`；
   - `summary.auto_passed = 0`，`flagged` 和 `unflagged` 分别计数。

## 3. 模块与函数签名

```
acceptance_desk/
├── __init__.py        导出 audit、validate_report、__version__
├── resources/lexicon.toml
├── text.py            规范化、分段、断句
├── align.py           段落 / 句子对齐
├── lexicon.py         词表加载与匹配
├── rules.py           规则特征
├── models.py          NLI 与句向量
├── review.py          候选原因
└── report.py          audit() 与 validate_report()
tests/                 pytest，覆盖 §4 全部用例
```

```python
# text.py
@dataclass(frozen=True)
class Sentence:
    start: int; end: int; paragraph: int; text: str      # text == full[start:end]

def normalize(text: str) -> str: ...                     # 只统一换行
def split_paragraphs(text: str) -> list[tuple[int, int]]: ...   # [(start, end)]，已去掉空白段
def split_sentences(text: str) -> list[Sentence]: ...    # 全文 → 句子，位置为全文偏移

# align.py
@dataclass(frozen=True)
class Pair:
    alignment: str                                       # "1-1" | "1-2" | "2-1" | "0-1" | "1-0"
    original: Side; revised: Side                        # Side = (text, start, end, paragraph)，与 schema §4.1 一致

def align(original: str, revised: str) -> list[Pair]: ...   # 输入为规范化全文；不含完全相同的句对；按 schema §2.7 排序

# lexicon.py
@dataclass(frozen=True)
class Lexicon:
    version: str; max_gap: int; gap_stop: str
    entries: tuple[tuple[str, str, re.Pattern], ...]     # (category, term, compiled)，含 ignore
    patterns: dict[str, re.Pattern]

def load_lexicon(path: str | None = None) -> Lexicon: ...
def find_hits(text: str, lexicon: Lexicon, offset: int = 0) -> list[dict]: ...
    # 最左最长、不重叠；丢弃 ignore 命中；返回 {category, term, text, start, end}，位置为 offset + 局部下标

# rules.py
def rule_features(orig: Side, rev: Side, lexicon: Lexicon) -> dict: ...   # 返回 schema §5.3 的 rules 对象

# models.py
class FeatureModels:
    @classmethod
    def load(cls, cache_dir: str | None = None) -> "FeatureModels": ...   # 失败抛 ModelUnavailable
    def nli(self, premise: str, hypothesis: str) -> dict[str, float]: ...  # {"entailment","neutral","contradiction"}，保留 4 位小数
    def similarity(self, a: str, b: str) -> float: ...                     # CLS + L2 归一化后的点积，保留 4 位小数
    info: dict                                                            # 填入 run.models

# review.py
def candidate_reasons(alignment: str, features: dict, review_config: dict) -> list[dict]: ...   # schema §6 的顺序

# report.py
def audit(original: str, revised: str, *, mode: str = "auto",
          lexicon_path: str | None = None, model_cache: str | None = None) -> dict: ...
def validate_report(report: dict, original: str, revised: str) -> list[str]: ...
    # 按 schema §9 逐条检查，返回错误信息列表，空列表表示通过；original 和 revised 需先规范化
```

以上签名是约定。可以新增内部辅助函数；如需改动这些公开函数的参数或返回结构，在 PR 里说明。

## 4. 验收用例

全部写进 `tests/`。标“rules_only”的用例不需要模型；标“full”的用例在 `.model-cache/` 不存在时用 `pytest.skip` 跳过。

| # | 输入 | 期望 |
|---|---|---|
| A1 | `schema.md` §8 的示例输入，rules_only | `changes` 的 `id`、`alignment`、两侧 `text/start/end/paragraph`、`features.rules`、`reasons` 中非 nli 来源的部分，与 §8 示例逐字段相同；`nli` 和 `similarity` 为 `null`；nli 来源的原因不出现；c004 只剩 `number_added` 一条原因；`flagged` 共 5 条，c005 为 false；全部 `pending`，`auto_passed == 0`；`validate_report` 返回 `[]` |
| A2 | 同 A1，full | 结构同 A1；每个 1-1 都有 `forward` 和 `backward` 两组概率，各自和为 1（误差不超过 0.001），`similarity` 在 [-1, 1] 内；`run.models` 的 revision 与 Step 1 一致；`validate_report` 返回 `[]`。概率的具体数值不做断言 |
| A3 | `("", "")` | `changes == []`，统计全为 0 |
| A4 | `("", "甲。乙。")` | 2 条 `0-1`，原稿侧均为 `start == end == 0`、`paragraph is None`；改稿侧区间分别为 `[0,2)` 和 `[2,4)` |
| A5 | `("甲。乙。", "")` | 2 条 `1-0`，改稿侧均为 `[0,0)`、`paragraph is None` |
| A6 | 原稿与改稿相同 | `changes == []` |
| A7 | `"a\r\nb"` 风格输入：`("问卷可能有效。\r\n\r\n结论成立。", "问卷有效。\r\n\r\n结论成立。")` | 1 条 1-1，区间基于规范化文本：原稿侧为 `[0,7)`；`hedge_removed == ["可能"]` |
| A8 | `("本研究采用问卷调查，并在三所高校收集数据。", "本研究采用问卷调查。数据在三所高校收集。")` | 1 条 `1-2`，改稿侧 `text` 为两句相连的文本，区间为 `[0,20)` |
| A9 | 断句：`"准确率提高了3.5%（见表1。数据截至2025年）。他说：“结果显著。”随后的实验……仍在进行；结论待定！？最后一句"` | `split_sentences` 得到 4 句，区间依次为 `[0,26)`、`[26,36)`、`[36,54)`、`[54,58)` |
| A10 | 重复句：`("同上。结论成立。同上。", "同上。结论成立。同上！")` | 1 条 1-1，两侧区间都是 `[8,11)`，不是 `[0,3)` |
| A11 | 词表重叠：`find_hits("在一定程度上提高了效率")` | 只有 1 个命中：`qualifiers` / `在一定程度上` |
| A12 | `find_hits("这不可能成立，可能性很小")` | 只有 `certainty` / `不可能`（“可能性”被 ignore 挡掉） |
| A13 | `find_hits("相关研究表明二者相关")` | 只有 1 个 `correlation` 命中，位置为 `[8,10)` |
| A14 | `find_hits("由此可见，因此")` | `slop` / `由此可见`，以及 `connective` / `因此` |
| A15 | 模板：`find_hits("随着人工智能技术的快速发展")` | `slop` / `随着…的快速发展`，`text` 为整句 |
| A16 | 模板不跨句：`find_hits("随着技术进步。社会的发展")` | `[]` |
| A17 | 次数：原句 `"可能A，可能B。"`，改句 `"可能A，B。"` | `hedge_removed == ["可能"]`；`delta["qualifiers"] == {"可能": -1}` |
| A18 | 因果升级：`"A与B相关。"` → `"A导致B。"` | `causal_upgrade is True` |
| A19 | 连接词：`"A与B相关。"` → `"因此A与B相关。"` | `causal_upgrade is False`；`connective_added == ["因此"]` |
| A20 | 数字与引用：`"研究[3]发现。"` → `"研究[3]发现，2020 年增长 12％。"` | `numbers_added == ["2020年", "12%"]`；`citations_added == []` |
| A21 | `"研究发现增长。"` → `"研究（张三，2020）发现增长。"` | `citations_added == ["（张三，2020）"]`；`numbers_added == []` |
| A22 | 打包 | `uv build` 生成的 wheel 包含 `acceptance_desk/resources/lexicon.toml`；在 Python 3.10 下 `load_lexicon()` 可用（通过 tomli） |

A11–A21 的期望值已由接口会话用参考匹配脚本核对过（脚本在会话临时目录中，不进仓库）。A9 的区间由按 §2.2 规则写的参考断句代码核对。

## 5. 完成标准

- `uv run pytest` 全部通过，full 类用例在本机有模型时实际运行，不允许被跳过；
- 对 §8 示例运行 `audit()`，结果经 `validate_report()` 检查无错误；
- PR 以 `contracts-v01` 为 base，描述中写明所依据的提交号、各验收用例的通过情况，以及与本文件不一致的地方。

## 6. 尚未决定、留给后续阶段的事项

- `PAIR_MIN_RATIO`、`review_config` 两个 NLI 阈值都是初始值，选定流程见 §7。选定后把 `review_config.tuned` 设为 `true`。
- 跨段落移动的句子目前按删除加新增处理。
- 中文带量词整数（如“三轮”“两所”）进入 `numbers_*`；裸数字、中文小数/分数和财务大写仍不识别。
- 分类器训练（#7）完成后，`classification` 和 `needs_review` 的切换方式见 schema §7。

## 7. 实验划分

所有阈值和超参数都在验证集上选定，最终的真实测试集只用于配置冻结后的评测：

1. **训练集与验证集**：
   - 合成训练集（#4）按原稿篇目切分为训练集和验证集，同一篇原稿的样本只进其中一边，避免同源句子泄漏；
   - 分类器在训练集上训练。
2. **在验证集上选定**：
   - `PAIR_MIN_RATIO`；
   - `review_config` 的两个 NLI 阈值；
   - 分类器的超参数和 `run.classifier.threshold`，以高风险召回率不低于 85% 为前提，使推给用户的条数最少；
   - 特征消融中的特征组合。
3. **冻结**：把选定的配置连同词表版本、模型 revision 和代码提交号一起记录下来。冻结之后不再改动。
4. **真实测试集只评测一次**：
   - 约 100 条双人标注的真实修改（#5），在配置冻结后评测一次，报告召回率、精确率、F1、混淆矩阵和每篇推送条数；
   - 不根据测试结果回头调阈值；如果确需调整，重新冻结配置，并在报告中写明调整过程和两次结果。
5. **试标数据**：30 条试标样本（#3）只用于校准标注手册，不进入训练集、验证集或测试集。
