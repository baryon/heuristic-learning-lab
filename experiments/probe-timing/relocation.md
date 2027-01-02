# 目录修正记录

T44 最初误用了 T5 已在使用的 experiments/timing。在 d9e6598 中，T44 的协议覆盖了旧协议。第一次执行 score44.py --record 时，归档函数 keep 遇到已有的 T5 summary.json，抛出 ValueError，首轮写入停止，未改写旧成绩。此时研究程序已封存，两批程序和全部分支已经执行完成，分组的初步结果已经打印。

在 f5afe24 中将 T44 移到 experiments/probe-timing，并从 36c92fb 恢复 T5 协议。T5 的整棵目录在这两个提交中标识均为 `f78ba6f2f3fefddbab1b34e2e0ac80343d3a12df`。可从仓库根核对。

```sh
git diff --exit-code 36c92fb f5afe24 -- experiments/timing
git rev-parse 36c92fb:experiments/timing f5afe24:experiments/timing
```

[原始封存记录](original-seals/)保留迁移前的 83 份摘要。对应的[现用封存记录](seals/)只替换文件路径前缀，时间、摘要和顺序保持不变。[独立复核](audit44.py)逐字节检查这一条件并核对文件内容。迁移后用相同的 score44.py 对已有结果重新计分，随后从干净副本重放。T5 的测试、主评分、补充参照、恢复分析与页面校验均复核。
