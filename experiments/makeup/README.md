# T26 · 补查与同件复发

[正文](../../docs/28-makeup.zh-CN.md) · [复发比例和逐日检查](../../docs/makeup.html) · [事前方案](protocol.md) · [统计结果](summary.json)

## 复核

在仓库根目录使用 Linux 和 CPython 3.14.4 标准库。保留 T23 至 T25 目录。重跑直接载入本地已提交的程序，无安全沙箱。以下命令只读档案。

```sh
python3 -ISB experiments/makeup/test_makeup.py -v
python3 -ISB experiments/makeup/score.py
python3 -ISB experiments/makeup/viewer.py --check
python3 -ISB experiments/makeup/repair.py rerun --jobs 8
```

[初始清单](record/lock.json)锁定协议、[运行器](repair.py)与 [T25 摘要](../handoff/archive.json)，随后抽[新种子](record/seeds.json)。本机记录时间和文件摘要，无外部预注册。T23 生成设备和普通作业，T24 给出两种对照日历，T25 给出观察窗。每个种子取 T23 换件情形的首段，枚举后续环境。使用正常读数提前生成原计划，修正规则每日只接收当天的原目标，另与 T24 按日生成的原计划逐笔核对。

[执行记录](record/streams.json.gz)按种子顺序保存为压缩的 JSON 数组，每块有 80 条记录，键为作者、环境和安排，用连字符分隔。direct 与 later 后缀为新工具编号，again 是原件复发，clear 是一直正常。四种安排分别为 plan、focus、once、roll。每条记录含每日收工判断 states、检查日与取件串和读数 checks、普通作业预测错的日期 miss、执行异常 error。[回执](record/receipt.json)核对压缩文件与抽样的先后。

[评分器](score.py)重建状态对应的普通作业预测和复查读数，按日验证替换与顺延，核对不同环境在第二次变化前的共同历史，再按基础种子汇总。n 为作业流数。days 是指定 36 天内的正确天数总和。reached 为窗内至少一次报对的流数，包括恰好保留旧报告的情况。clear 组计算报正常。full、probes、miss 分别是全程正确天数、复查次数和普通作业预测错误次数。gap 是两次变化之间正常日的正确天数。carried 补充记录第二次变化的前一天已经报告该件的次数，用于识别过期报告。

once_pair、roll_pair 都与 focus 配对。wins 和 losses 为改对、改错的天数。saved、lost 是从漏检到检出和从检出到漏检的次数。plan_saved 是挽回中原计划可发现的次数。earlier、later、same 是双方检出时首次命中提前、推迟与同日的次数，neither 为都没检出。每条改变了检出结果的流核对同一天两条取件串实际读数是否能区分目标。interval 为每流平均正确天数差和按种子成组重抽的 95% 百分位区间，参数见事前方案。混合比例图与持有旧报告的检查为事后分析。

[文件摘要](archive.json)覆盖本目录除清单自身和 Python 缓存以外的文件。生成的交互页用 viewer.py 单独核对。
