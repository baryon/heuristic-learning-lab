# T15 · 无编号设备上的自主实验

[正文](../../docs/17-unlabeled.zh-CN.md) · [实验回放](../../docs/unlabeled.html) · [事前方案](protocol.md) · [完整统计](summary.json)

## 复核

从仓库根目录运行。参考环境为 Linux x86-64、CPython 3.14.4，只用标准库。前两项和网页核对都不运行新增作者程序。最后一项在本地工作进程中运行经查看的提交并比较解压后的每个字节，可按机器调整并发数。代码加载不提供安全沙箱。

```sh
python3 -ISB experiments/unlabeled/test_unlabeled.py -v
python3 -ISB experiments/unlabeled/score.py
python3 -ISB experiments/unlabeled/viewer.py --check
python3 -ISB experiments/unlabeled/run.py rerun --jobs 8
```

## 时间与证据

两位作者各自继续 T14 的上下文。个人目录最初只有[新题面](brief.md)和自己的旧程序。作者可以自造订单与设备。没有发放 T14 正式成绩、新机制或出题文件。共用机器，按任务指令隔离。[开发前清单](record/lock0.json)锁定题面、[生成器](world.py)、约定与旧程序等。[交付清单](record/lock1.json)加入新增程序、说明和[运行器](run.py)。两人都交付才抽取[测试种子](record/seeds.json)。时间和摘要仅为本地记录。

| 作者 | 原程序 | 新增程序 | 预测依据 | 逐台记录 |
|---|---|---|---|---|
| B | [skill.py](../fleet/record/B/skill.py) | [induce.py](record/B/induce.py) | [说明](record/B/note.md) | [CSV 压缩包](record/B.csv.gz) |
| C | [skill.py](../fleet/record/C/skill.py) | [induce.py](record/C/induce.py) | [说明](record/C/note.md) | [CSV 压缩包](record/C.csv.gz) |

## 复算口径

- 每行一台在一种安排下的完整记录。i 为从零开始的种子索引，kind 为真实规律，mode 为安排。tape、slots 是七步作业与位置，test、answers 是实验与位置，空串表示没有实验。novel 为程序是否报告新规律。status 是运行状态。predictions 顺序拼接 64 条长度十二的订单预测。读取数字串要保留前导零。输入订单可由种子恢复。
- active 为自选实验，random 为等长随机实验，logs 只用作业，bank 为使用自选实验与原有七种规则的参照。bank 按正确位置数从多到少选择，平局依次优先 C、A、B、D、E、F、G 号设备，对应七种旧规律。H 与 C 重复。T14 两份终稿都包含同样的七种行为。新规律指 T14 真实设备中没有的规律。
- [计分端](score.py)核对每条输入、预算、实测、旧程序参照与按种子配对的区间。by_kind 单列各规律。known、hidden 分别汇总旧、新规律。每个作者和安排都有每组 896 台，每台 64 笔订单，每笔十二个位置。correct 是整单命中数，hits 是正确位置数，perfect 是全部 64 条均命中的台数。novel 是报告新规律的台数，refuted 是观测无法由七种旧规律中任何一种完全解释的台数。silence 是旧规律已被排除但仍未报告的台数，early 是仍有旧规律相容时报告的台数。errors 单列运行失败。
- active_minus 为自选减对应参照的整单命中率差，单位为百分点。每个种子内先按七种机制等权平均差值，再用同一批抽样索引做配对重采样。不能把共享证据或机制的订单当作独立的重复实验。[摘要](archive.json)覆盖本目录除自身与 Python 缓存以外的文件，跨轮输入另按开发前清单核对。

交付后另用 `python3 -ISB experiments/unlabeled/coverage.py` 检查两份程序的主要候选表，直接加载作者代码。逐一对照全部五步取件和 8,192 条测试订单，列出与新机制预测全同的表项索引，从零开始。此项用于限定“发现”的含义。有限序列上的一致性不能证明在任意长订单上等价。
