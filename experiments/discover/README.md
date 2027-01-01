# T29 · 从可见记录提出新变量，封存追加实验后修订

[正文](../../docs/31-discover.zh-CN.md) · [重分日志与对照复测](../../docs/discover.html) · [事前约定](protocol.md) · [完整统计](summary.json)

## 复核

Linux 和 CPython 3.14.4 标准库。仓库根目录执行，保留 T23 至 T28 目录。运行器直接加载已提交的代码，无安全沙箱。以下命令只读封存记录。

```sh
python3 -ISB experiments/discover/test_discover.py -v
python3 -ISB experiments/discover/score.py
python3 -ISB experiments/discover/viewer.py --check
python3 -ISB experiments/discover/discovery.py rerun --jobs 16
```

[交付和运行程序](discovery.py)重建四条旧日志、两份追加实验和所有新系列。[评分器](score.py)另按作者预先写下的判断条件核实是否通过，并依据真实检查读数重新计算得分。时间和摘要来自本机，无外部预注册。原作者分别在独立上下文和工作目录中开发，共用模型和主机，按指令隔离。题面和证据之外没有给作者提供真实状态、参考点或另一位作者的方案。

## 三次封存

1. [初始清单](record/logs-lock.json)和[开发种子](record/logs-seeds.json)先后生成。把[新题面](brief.md)、[原接口](../drift/brief.md)、[B 原程序](../drift/record/B/policy.py)或 [C 原程序](../drift/record/C/policy.py)和各自的日志交付。每台五列为旧件、当前铭牌、常规建议、实际取件串和真实位置串。[开发回执](record/logs-receipt.json)覆盖两份日志。
2. [候选解释与实验清单](record/test-lock.json)锁定两份假设和探查程序，再抽[确认种子](record/test-seeds.json)。每台只允许一次检查，返回四列，不包含常规建议。两位作者拿到的是同一批设备上各自实验的结果。[确认回执](record/test-receipt.json)
3. [修订清单](record/final-lock.json)锁定最终程序和判读，再抽[独立复测种子](record/final-seeds.json)。[原始记录](record/series.json.gz)按基础种子顺序保存，每块 28 条系列。字段同 [T27](../drift/README.md)。[复测回执](record/receipt.json)记录压缩文件摘要。开发和确认记录均未用于正式评分。

| 作者 | 可见日志 | 预先约定 | 追加实验 | 实测记录 | 修订代码 | 作者判读 |
|---|---|---|---|---|---|---|
| B | [四条](record/B/logs.json) | [假设](record/B/hypothesis.md) | [程序](record/B/probe.py) | [读数](record/B/test.json) | [程序](record/B/revised.py) | [说明](record/B/note.md) |
| C | [四条](record/C/logs.json) | [假设](record/C/hypothesis.md) | [程序](record/C/probe.py) | [读数](record/C/test.json) | [程序](record/C/revised.py) | [说明](record/C/note.md) |

## 统计口径

visible 按首台、相邻铭牌相同或不同，分开统计实际查旧件和其他件的次数与命中数。confirm 按有向铭牌对列出查旧件和查其他件的分母与命中数。adequate、direction、passed 分别检查样本量、方向、完整条件。delta 是两类设备查旧件的命中率差。same_gain 是相同组查旧件相对其他件的优势，different_gain 是不同组查其他件相对旧件的优势。两份阈值均为作者自定，无法充当显著性检验。

totals 的键按作者、情境、版本、窗口排列。same、different 表示哪种相邻铭牌关系对应高风险，reverse 为两种关系先后出现，swap 和 noise 是 T28 对照，rise 是 T27 总体升高。old 和 new 各自自主选择，usual 为新版只执行常规建议。first、before、after、last 各计 96 台，full 计 540 台。前后窗口以每个种子的参考点为界，恒定条件使用配对反转时间。首台没有前驱，开发与确认的关系分析略去首台，正式评分包含首台。

hit 是实际检出数。high_n 和 low_n 按实际风险统计台数，high_ok 和 low_ok 是常规建议方向正确数。mixed 为两种风险均有的系列数，both 表示其中两个方向各至少 75% 正确的系列数。checks_old 是实查旧件次数，errors 是异常未完成台数。refs 含固定跳过、固定检查、知风险和总故障数。pairs 为每系列检出差的均值和 95% 配对重采样区间，main 提取 same 下新版自主与旧版自主的差值。方法见事前方案。

access 是结果出来后的补充分析。仅看 different 条件，去掉每系列首台，统计相邻铭牌不同的设备数 opportunities、其中实查旧件次数 tested、从未这样检查的系列数 never、首次这样检查偏离常规建议的系列数 first_override、全部临时改查旧件次数 overrides 和这些临时检查的命中次数 new_evidence。该分析用于理解错误建议会排除哪些证据。

[摘要清单](archive.json)覆盖本目录除自身和 Python 缓存外的文件，生成的交互页另行核对。
