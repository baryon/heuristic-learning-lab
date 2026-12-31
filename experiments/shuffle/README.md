# T16 · 交换同一批实验

[正文](../../docs/18-shuffle.zh-CN.md) · [查每台设备的原配与打乱结果](../../docs/shuffle.html) · [事前约定](protocol.md) · [统计](summary.json)

## 复算

在仓库根目录使用 Python 标准库。原环境为 Linux x86-64、CPython 3.14.4。运行测试与完整重跑会在本地加载已归档的 T15 程序，没有代码沙箱。所有复核命令保留原始文件。

```sh
python3 -ISB experiments/shuffle/test_shuffle.py -v
python3 -ISB experiments/shuffle/score.py
python3 -ISB experiments/shuffle/viewer.py --check
python3 -ISB experiments/shuffle/trial.py rerun --jobs 8
```

## 如何检查这个对照

1. [本地锁定](record/lock.json)覆盖运行器、约定、T15 的设定、两份作者程序与原始记录等依赖。随后才抽取[新种子](record/seeds.json)。时间与摘要均仅在本地记录。T15 最常用的实验根据各自原始记录重新统计，平局按字典序选取。作者没有接触本轮测试数据或更改代码。
2. [执行器](trial.py)先为每台生成独立作业、订单和随机实验，再抽一张本区组共用的随机排列。两名作者使用相同的设备和排列。每位作者为各台所选的原配序列只在该作者内部重排。接收设备生成新读数。各条件都重新拟合。预测函数接受每条订单及其各个前缀，核对输出一致后拼接保存。
3. [B 记录](record/B.csv.gz)与 [C 记录](record/C.csv.gz)均按区组 block、规律 kind、分配 mode 逐行存放。matched 是原配，shuffled 是打乱，fixed 使用 T15 最常选的序列，random 为独立随机取件。tape、slots 为作业与位置，test、answers 为取件与位置。novel 是程序是否报告超出七种旧规律。prediction 是每台 32 条十二步订单的位置串，保留前导零。订单和排列按种子复建。
4. [计分端](score.py)核对每台拿到的实验、读数与预测。对同一设备，若两组拿到同一取件序列，还检查命中数是否相同。correct 为整单命中数，rate 为百分比，same 是与原配序列相同的台数。alarm 表示可见记录已排除七种旧规律，new_alarm 表示作业还未排除、增加实验后才排除。remaining 是十四种真实机制中能解释记录的数量分布。unique 是只剩真值的台数，unique_error 是其中至少一条订单预测有误的台数。作者的候选表远大于十四种。
5. matched_minus 为原配减相应对照，单位是百分点。每个区组先平均设备分差再重采样。wins、ties、losses 为逐台命中数比较。all、known、hidden 分别统计全部、七种旧规律和七种新规律。by_kind 再分机制报告。单元测试复核排列、计数、固定序列的十四个读数及正文事后举例的候选表索引。[档案摘要](archive.json)覆盖本目录除自身与 Python 缓存外的全部文件。
