# data/

See the table below before adding manuscripts or annotation files.

| 目录 | 内容 | 是否提交 |
|---|---|---|
| `raw/` | 组员自己的原稿 | 否，网盘共享 |
| `revised/` | Claude Code 等 agent 改出来的改稿 | 否，网盘共享 |
| `labels/` | 双人标注结果 | 否，网盘共享 |
| `synthetic/` | 合成训练集的生成脚本与说明 | 只提交脚本，不提交含原文的数据 |
| `test/` | 真实测试集 | 否 |

原稿、改稿、标注里都有论文原文，规则写在根目录 `.gitignore` 里。
