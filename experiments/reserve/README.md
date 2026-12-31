# T8 · 留到第 64 步的实验

[研究报告](../../docs/10-reserve.zh-CN.md) · [调整设备构成](../../docs/reserve.html) · [事前约定](protocol.md) · [汇总表](summary.json)

## 从仓库根目录复核

```sh
python3 -ISB experiments/reserve/test_reserve.py -v
python3 -ISB experiments/reserve/report.py
python3 -ISB experiments/reserve/viewer.py --check
python3 -ISB experiments/reserve/run.py rerun --jobs 8
```

原始运行使用 Linux x86-64、CPython 3.14.4 和标准库。前两项验证预算、切换步、预留排期、样本与计分。第三项在内存重建交互图并核对文件。最后一项用 [T5 执行进程](../timing/worker.py)重新运行全部 10,240 条流，把逐步记录与 [CSV](record/) 按字节比较。重跑用临时目录，不改写档案。

## 数据从哪里来

[本地清单](record/lock.json)记录抽样前的方案和依赖摘要。[512 个种子](record/seeds.json)排除了 T5、T6 与 T7 开发和测试样本，生成顺序和文件校验见 [run.py](run.py)。使用 [T7 的两种流](../relapse/campaign.py)和同一份[计分逻辑](../relapse/score.py)。B0、C0 为 [T5 原版](../timing/programs/)，B1、C1 为 [T7 改写版](../relapse/programs/)。摘要和时间为本地记录，没有外部预注册。

auto 使用作者提交的原文件。其余三种排期在临时副本末尾追加一个继承原程序的类，只对 decide 返回的实验建议和测试输入做协议中规定的调整。没有给原策略提供当前环境、未来观测或排期类型。实际查询点由工作进程传回原 observe，已用次数不重置。只有成功执行的步骤计分，异常流保留在样本中。本次各组运行均无异常。

## 怎样复算一行

- 文件名由版本、排期、结局组成。recover 为不复发，relapse 为恢复后再次发生 K。i 为从零开始的配对号，moves 是 96 个出口数字，须保留前导零。requests 是排期调整后送给执行器的请求，等于实际查询的步号。没有单独记录被拒绝的内部请求。probes 按「步号、冒号、四位测试输入、一位无误记答案」保存。alarms 是报警步号。步号从 1 开始。
- [report.py](report.py) 按种子还原所有工件和含误记的验收。查询步得零分，其他步比较出口和验收。配对流在复发前的可见历史一致。检查 hold 与 auto 直到第四次提前查询前一致，三条预留排期在第 64 步前一致。
- 汇总中 scores 为每组总数。spent_four_before64 统计第 64 步前已经用完四次的流数。effects 的键按前者减后者读，phases 分别为前 63 步、第 64 步、最后 32 步的净分差总数。relapse 按复发是否晚于 64 分层，其中 auto 和 neutral 分别作为 check 的对照。posthoc_after_relapse 是事后追加的复发步至结束的得分总和。
- [档案摘要](archive.json)覆盖本目录中除摘要本身和 Python 缓存外的文件。跨轮依赖另按清单校验。网页根据原始记录生成。图中的复发率与晚复发占比为重新加权的设定值，改动滑块不会重新训练或改变程序。
