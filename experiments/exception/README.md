# T21 · 共用计数上限的失效范围

[研究报告](../../docs/23-exception.zh-CN.md) · [自己选择复查顺序](../../docs/exception.html) · [事前方案](protocol.md) · [精确结果](summary.json)

## 复核

在仓库根目录运行，保留 T20 依赖。使用 Linux 与 CPython 3.14.4 标准库。replay.py 会直接执行归档作者代码，未提供安全沙箱。以下命令不改写档案。

```sh
python3 -ISB experiments/exception/test_exception.py -v
python3 -ISB experiments/exception/replay.py rerun --jobs 8
python3 -ISB experiments/exception/score.py
python3 -ISB experiments/exception/frontier.py
python3 -ISB experiments/exception/viewer.py --check
```

[运行记录](record/lock.json)在执行前封存协议、模拟器、运行器、计分程序和 [T20 档案摘要](../horizon/archive.json)。记录为本地时间及文件摘要，没有外部预注册。本轮针对已知 T20 结果构造压力测试。无新抽样。

[重跑脚本](replay.py)取 T20 的目标 12、预算 16、单串最长 12 分组，重新执行持续累计和全体封顶 5 的初稿、终稿，逐项核对 [B](../horizon/record/B/plan.py) 和 [C](../horizon/record/C/plan.py) 的输出。完全相同的程序与输入复用结果。共核对 128 条记录、96 次不同调用。[输出](record/decisions.json)的键是阶段号接 T20 原键，[摘要](record/receipt.json)在重跑时复核。

七种设备的 24 条初始作业逐条与 T20 的累计组相同。首个实验在所有组一致。每次实测与 T20 两个对照中的一个逐位相同，因此旧程序第二次输入也必然完全相同。重跑脚本核对所有设置和批次后合并相同的决策。没有为五种变化另造输入或重新训练程序。

[设备代码](mechanism.py)用字符串表示所有封顶工具编号。空串表示全部持续累计，01234 表示全部封顶 5，单个数字表示仅该工具封顶 5。工具顺序的变化由每次读数后更新的分数和最近使用次序决定。[计分](score.py)对每次实际取件计算读数并过滤候选。复查程序由研究者提供，先验只含七种设置。无法确认时保留 T20 首选并报告未决。

## 结果字段

- original 逐台列出首个取件串、读数、原预测、加入五种变化后仍相容的设备、T20 随机订单和定向订单命中数、全部十二步订单上的错误数。true_for_all 只检验首选是否对该设备所有十二步订单都正确。
- results 的键为预算和复查方案。repeat、random、rotate 分别是重复检查 0、独立均匀选工具、按编号不重复轮换。每组先查 0。每种设置的 cases 是安排数，随机组精确枚举剩余所有选择。提前停时，未用的选择仍计入排列权重，不计入 cost。total 汇总七种设置。confirmed、false_sure、cost 是确定数、错误确信数、总取件数。correct、n、wins、losses 为定向订单命中、总数、相对原预测的改对与改错。exact_errors 累加所有十二步订单上的错误笔数。
- census 分别列出各重点工具的关键订单数及真正发生分歧的订单数。仅当取件前两件工具已分别取过六次和五次、末步读取这两者之一时有可能不同。其他订单的预测恒等，证明见正文。[预算核对](frontier.py)是事后分析，逐一枚举各个工具能提供的两类反馈，递归计算最多能确认几种设备。同样多时取七种设备总取件量最低的方案。
- [文件摘要](archive.json)覆盖本目录除自身和 Python 缓存外的文件。
