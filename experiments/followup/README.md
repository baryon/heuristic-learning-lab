# T24 · 保持检查日不变，替换复查目标

[研究报告](../../docs/26-followup.zh-CN.md) · [逐日比较](../../docs/followup.html) · [事前约定](protocol.md) · [原始汇总](summary.json)

## 复核

仓库根目录，Linux 与 CPython 3.14.4 标准库。保留 [T23](../patrol/README.md) 的归档，程序在本机执行，无安全沙箱。以下命令只读已有数据。并发数量可按机器调整。

```sh
python3 -ISB experiments/followup/test_followup.py -v
python3 -ISB experiments/followup/score.py
python3 -ISB experiments/followup/viewer.py --check
python3 -ISB experiments/followup/intervene.py rerun --jobs 8
```

看过 T23 成绩后决定比较方案。[清单](record/lock.json)先锁定协议、[运行器](intervene.py)及 [T23 文件摘要](../patrol/archive.json)，之后抽[新种子](record/seeds.json)。记录为本地时间和摘要，无外部预注册。[旧样本路径](record/prior.json.gz)与[新样本路径](record/fresh.json.gz)均是 gzip 压缩的 JSON 数组，按基础种子排列，键为情境、程序与安排，字段沿用 T23。旧样本 auto 和 periodic 逐项对照上轮原始记录。

## 固定日期的办法

- periodic 和 auto 原样调用 T23。plan 与 focus 各运行两个副本。负责安排检查的副本只看到普通订单和假设设备正常时的读数，按日推进，每次给出当天是否查以及查什么。真实设备副本负责更新判断，只接收当日真实作业和执行的实验。两个副本不共享记忆。没有任何副本看到未来订单或真实机型。
- plan 执行原定取件。focus 在完全相同日期执行，若前一天实际判断为工具 x 封顶，则用六次 x、编号循环的下一件五次、最后一次 x 检查 x。其余情况按计划取件。都用十次。程序更新时以实际执行内容为准。
- [统计脚本](score.py)逐日核对检查日期、改查目标、首次可辨证据前的一致性与收工状态。输入源在新样本与旧样本中分别统计，主比较只用新样本。用相同基础种子配对五种情境。按基础种子有放回重抽 10,000 次，固定种子 2401，取重采样均值的第 250 和 9,750 个顺序统计量。

## 字段

prior 是原有 80 组，fresh 是新抽 160 组。groups 沿用 T23 的[统计定义](../patrol/README.md)，altered 是 focus 实际替换的取件串数。pairs 的左侧是比较方案，右侧是参照。wins_normal、losses_normal 分别为真实正常日的改对和改错，changed 后缀为变化日。delta 是跨流正确天数净变化，mean、lo 和 hi 为每流均值差与区间端点。first_changed 对照首段首次检出日期，未检出也计为一种结果。recurrence 是第二段检出数净变化。cost_delta 是复查次数净变化。

[文件清单](archive.json)覆盖本目录除自身及 Python 缓存外的文件。
