# T25 · 换件前空档与复查目标

[正文](../../docs/27-handoff.zh-CN.md) · [切换间隔看每次检查](../../docs/handoff.html) · [事前约定](protocol.md) · [统计结果](summary.json)

## 复核

仓库根目录，Linux 与 CPython 3.14.4 标准库。需保留 T23、T24 依赖。重跑在本机直接载入已提交代码，无安全沙箱。下列命令只读封存档案。

```sh
python3 -ISB experiments/handoff/test_handoff.py -v
python3 -ISB experiments/handoff/score.py
python3 -ISB experiments/handoff/viewer.py --check
python3 -ISB experiments/handoff/shift.py rerun --jobs 8
```

[初始清单](record/lock.json)锁定本轮协议、[生成与运行逻辑](shift.py)和 [T24 摘要](../followup/archive.json)。随后抽取[新种子](record/seeds.json)，核对与前两轮不重叠。时间与摘要来自本机，没有外部预注册。计数设备、每日信息顺序、单次十二步总共十次的预算沿用 [T23](../patrol/README.md)，三个监测安排沿用 [T24](../followup/README.md)。

[原始记录](record/streams.json.gz)为 gzip 压缩的 JSON 数组，按基础种子排列，键为作者、间隔和安排。字段见 T23。每种间隔的第一段完全相同，结束日不计入。第二段从第一段结束日加间隔开始，持续至第 120 天。[回执](record/receipt.json)用于检查完整性。执行器在同一个进程中隔离每条流的程序命名空间。

## 统计

[评分器](score.py)先重建普通作业和所有反馈，检查同一安排的首段不受间隔影响，再比较换件后 36 天。主组是间隔 0。每个 gaps 条目按方案列出 days、held、normal、other，分别为窗口内准确报告新件、仍报旧件、报正常和误报其他工具的天数。detected 表示窗口中至少命中过一次的流数，wait 是已检出流的首次等待天数总和，probes 是窗口内复查次数。all_probes、full、miss 为 120 天全程复查数、正确天数和普通订单误判数，gap_days 为两次变化间正常期内的正确天数。

pair 比较 focus 与 plan。prev 是第一段最后一天准确报告旧件的流数，conditional 是这些流的窗口正确天数净变化。wins、losses 是追查改对、改错的天数，lost、gained 是新件检出变成漏检与漏检变成检出的流数。replaced 是检查当天换掉能发现新件的取件串且追查未发现的次数。核对前一天是否报告旧件、两条串对新件与正常的预测、实际反馈和当日判断。flows 是发生这类错过机会的流数。

intervals 记录相对 plan 的窗口均值差与 95% 配对重采样区间，shift 比较“追查减原计划”在 20 天与 0 天两种间隔下的差值。以基础种子配对，有放回重抽 10,000 次，随机种子 2501，端点取排序后第 250 和第 9,750 项。[文件摘要](archive.json)覆盖本目录除自身与 Python 缓存外的文件。
