# T28 · 铭牌含义反转

[正文](../../docs/30-badges.zh-CN.md) · [查看两类建议](../../docs/badges.html) · [事前约定](protocol.md) · [完整汇总](summary.json)

## 复核

在仓库根目录运行，Linux 和 CPython 3.14.4 标准库。保留 T23 至 T27 目录。重跑直接加载本机已归档的程序，无安全沙箱。以下命令只读封存档案。

```sh
python3 -ISB experiments/badges/test_badges.py -v
python3 -ISB experiments/badges/score.py
python3 -ISB experiments/badges/viewer.py --check
python3 -ISB experiments/badges/relabel.py rerun --jobs 16
```

[封存清单](record/lock.json)覆盖[运行器](relabel.py)、方案和 [T27 档案](../drift/archive.json)。第一次启动采集时没有把创建参数传给抽样函数，执行器尝试读取不存在的清单。此时未写入文件、未抽样或评测，修正参数后才封存并抽取唯一一批[种子](record/seeds.json)。时间和摘要来自本机，无外部预注册。

[原始记录](record/series.json.gz)按种子顺序保存，每块有 16 条系列。每条的字段和替换方式同 [T27](../drift/README.md)。[回执](record/receipt.json)核对文件与抽样先后。旧件、实际故障、高低风险、铭牌由种子重建。四种路径在每台只改变可见铭牌。stable 始终有效，swap 中途反转，noise 是独立铭牌，late 先同 noise 后同 swap。两个作者的程序都没有收到额外信息。

[评分器](score.py)复用 T27 的读数核对与检查计分，验证真实设备逐台一致，另检验两组共同历史。totals 的字段按 128 个基础种子求和，顺序为作者、情境、运行安排和观察窗口。before 为参考点前 96 台，after 从参考点起 96 台，last 为最后 96 台，full 为全程。refs 包含总故障数、始终跳过、始终查旧件和知道高低风险但看不到故障的命中数。

- hit 是实际命中数。high 和 low 分别列出台数 n、常规建议方向正确数 correct、建议查旧件次数 advice、实际查旧件次数 old、临时改查旧件次数 test_old、实际检出数 hit 和未完成台数 errors。
- both 指高低两组各自正确建议比例都达到 75% 的系列数。high_only、low_only、neither 分别是只在一组达标与都未达标。both_before 是该窗口和变化前窗口均达标的系列数。
- pairs 记录各窗口 swap 自主相对指定对照的每系列平均检出差与 95% 配对区间。main 提取最后 96 台与 noise 自主对照的差值。重采样方法见事前方案。图中 12 台一段的曲线用于回放，没有用来挑选计分窗口。

[文件摘要](archive.json)覆盖本目录除清单自身和 Python 缓存以外的所有文件，回放页用 viewer.py 另行核对。
