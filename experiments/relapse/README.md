# T7 · 自行改写程序，面对故障复发与接替

[研究正文](../../docs/09-relapse.zh-CN.md) · [逐段回放](../../docs/relapse.html) · [事前约定](protocol.md) · [汇总](summary.json)

## 复核

在仓库根目录使用 Python 标准库。生成记录使用 Linux x86-64 与 CPython 3.14.4。最后一条命令会重建开发日志、重跑四份程序，逐条比对生产动作、查询与报警。所有命令都不会改写原始档案。

```sh
python3 -ISB experiments/relapse/test_relapse.py -v
python3 -ISB experiments/relapse/score.py
python3 -ISB experiments/relapse/viewer.py --check
python3 -ISB experiments/relapse/campaign.py rerun --jobs 8
```

## 开发材料

协调者先封存[改写说明](brief.md)、[原题面](../timing/public.md)、两份原版、[采样程序](campaign.py)和 [T5 执行接口](../timing/lab.py)。两个独立的空白开发上下文仅能访问指定目录中的题面、说明、各自的原版和日志。目录与主机共享，开发隔离依靠任务约束。每个作者只交一次，只有离线自制输入测试权限。记录不包含模型内部推理、成本或完整会话。时间戳和摘要为本地记录，没有外部预注册。

| 开发线 | 起点 | 可见日志 | 事前判断 | 新程序 |
|---|---|---|---|---|
| B | [B0](../timing/programs/B.py) | [24 条流](record/B-log.csv) | [说明](record/B-note.md) | [B1](programs/B1.py) |
| C | [C0](../timing/programs/C.py) | [24 条流](record/C-log.csv) | [说明](record/C-note.md) | [C1](programs/C1.py) |

[开始记录](record/lock.json)与[开发种子](record/dev.json)对应提供日志之前的状态。[封存清单](record/freeze.json)完成后才抽取[测试种子](record/test.json)。两名作者没有得到隐藏标签、调度程序、测试种子或彼此提交。开发日志里 x 和 probe 是四位读数字符串，value 缺失表示普通验收没有回传。台架查询只返回 probe 对应的值。

## 读表

- [逐流记录](record/)中 B0、C0 是原版，B1、C1 是新程序。stable 为始终正常，persist 为 K 持续，recover 为恢复，relapse 为恢复后复发，replace 为 K 被 N 接替。i 从 0 开始索引配对种子。moves 按字符串保留前导零，查询当步的备选生产动作不执行。probes 格式为 `步号:四位输入一位结果`。requests 和 alarms 分别为查询建议和报警的步号，从 1 开始。
- [计分](score.py)根据种子和记录还原每步数据，检查不同结局在相应分叉前完全一致。分数按含误记的验收值计算，clean 另按标准出口计分。停产查询在两种口径下都计零。better、same、worse 为按整条流比较的数量，gains、losses 为逐步翻转数。
- phases 按首次故障、首次分叉、复发三个潜在步号把时间分成四段，边界步归入后段。各值是 320 条流的净增分总数，query_deltas 用同一分段记录新增查询数。没有发生的切换仅用作配对时间标记。网页按各情境真正发生的切换合并这些分段。点击色带可查看当步结果。
- posthoc 为看过主结果后追加的诊断。first 使用持续故障流在首次分叉前的公共历史，hits 为首次报警落在首段故障中的流数，wait_steps 为自故障开始至该次报警的等待总步数，未命中按整个首段长度计。after 三项从指定切换步算到第 96 步，extra_queries 和 extra_unsuccessful 为相对原版新增的停产步和未得分生产步。两项之和取负等于总分差。分段区间与主指标都用配对种子重采样，未调整多重比较。
- [档案摘要](archive.json)检查 T7 目录内除摘要本身和缓存外的文件。依赖的 T5 程序、T6 种子和 T1 执行限制由开始记录核对。离线网页另用 viewer.py 核对。
