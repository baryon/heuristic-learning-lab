# T5 · 自主实验的时机与成本

[中文复盘](../../docs/07-query-timing.zh-CN.md) · [逐步回放](../../docs/query-timing.html) · [题面](public.md) · [主方案](protocol.md) · [追加参照](supplement.md)

## 核对与重跑

在仓库根目录运行。采集使用 Linux x86-64 和 CPython 3.14.4。程序仅使用标准库和仓库已有的 T1 工作进程限制。以下命令均只读归档。评分和页面检查无需执行候选程序。

```sh
python3 -ISB experiments/timing/test_timing.py -v
python3 -ISB experiments/timing/score.py
python3 -ISB experiments/timing/four.py
python3 -ISB experiments/timing/recovery.py
python3 -ISB experiments/timing/viewer.py --check
```

下列命令重新执行四种主排期和一次追加实验，将动作、建议、查询与报警逐行比对。单台机器的进程数可通过 --jobs 调整。重跑固定程序不增加独立开发次数。直接在本地打开 HTML 即可离线核对四种主排期，不需要服务器。

```sh
python3 -ISB experiments/timing/lab.py --jobs 8
python3 -ISB experiments/timing/four.py --rerun --jobs 8
```

## 复核路径

- 协调者依据 T4 设计实验。两个独立上下文 B、C 只见同一份 [public.md](public.md)，分别写下 [B 的预测](record/B.md)和 [C 的预测](record/C.md)，提交 [B 程序](programs/B.py)和 [C 程序](programs/C.py)。题面没有规定具体定时排期。两人都以定时四次为预期对照，因此在抽样前增加了一项单列比较。未向作者提供正式或开发成绩。
- [开始记录](record/start.json)锁定题面、出题器和主方案。[提交清单](record/freeze.json)锁定程序、预测及补充说明，之后抽取 [320 个基础种子](record/seeds.json)。工作目录按任务约束隔开，共用主机，未做系统级开发隔离。记录为本地时间戳和文件摘要，未作外部预注册。
- [出题器](world.py)给出每步读数、计分值、能否看到反馈及实际状态。[裁判](lab.py)在收到建议后才决定是否执行查询。独立 [子进程](worker.py)按流新建实例，每步先发动作、建议及候选查询，之后才收到实际执行标记和可见反馈。子进程等待响应限 2 秒，启动限 5 秒，题面的时间量级仅为性能目标。回放中显示的隐藏状态和完整验收值在运行时不可见。
- [原始记录](record/)按开发者、反馈频率和情境分表。stable 为始终正常，known 为已见故障持续，new 为陌生故障持续，return 为已见故障出现后恢复。full 每步回传，sparse 以 1/8 概率回传。four 前缀为追加的四次定时实验。主对照的 fixed 是两个定时点，none 始终生产，auto 自主，yoked 互换。
- pair 从 0 到 159，side 为 0 或 1，网页显示为 1 号线和 2 号线。基础种子索引为 2 × pair + side。moves 按 96 位字符串保存每步备选生产动作，需保留前导零。requests 是程序建议查的步号，probes 是实际执行的查询，格式为 `步号:四位输入一位结果`。alarms 为报警步号。步号从 1 开始。被查询占用的当步生产动作不执行，计零分。误记也按验收值计分。
- [主结果](summary.json)含按情境分组的 score（每流平均分）、clean（按未误记标准出口重新评分）、alarm（只计首次报警）、query_delay（真实故障期间首次查询的等待步数）和逐项比较。forgone 是自主程序在查验当步原本给出的生产动作可以得到的分数。costs 则以独立执行的不查程序为基准，两个口径的历史可能不同。另见[四次定时结果](four.json)和[事后按故障前、中、后分段的分析](recovery.py)。
- [归档摘要](archive.json)包含本目录下除自身与缓存外的文件和 T1 工作进程模块。HTML 在目录外，另以 viewer.py --check 复核。
