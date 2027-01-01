# T35 · 分层验证能否改善净收益估计

[研究报告](../../docs/37-strata.zh-CN.md) · [名额分配交互实验](../../docs/strata.html) · [事前方案](protocol.md) · [汇总结果](summary.json)

## 复核

仓库根目录执行。原环境为 Python 3.14.4 标准库、Linux x86-64、libseccomp。仅运行可信的本地程序，不需要网络或模型。原 RGB 执行器每步时限两秒，全量重跑使用最多 16 个并行进程。

```sh
python3 -ISB experiments/strata/test_strata.py -v
python3 -ISB experiments/strata/analyze_strata.py
python3 -ISB experiments/strata/analyze_strata.py --full
python3 -ISB experiments/strata/reader.py --check
```

[计分脚本](analyze_strata.py)核对封存的时间顺序、开局去重、全部排序和选样、六份实际交付的首轮样本以及所有统计。加 --full 重跑 78 个批次，核对逐局胜负、分数、步数与轨迹摘要，忽略实际执行时间和隔离标志差异。去掉 reader.py 的 --check 即从归档重建 HTML。页面在本机独立运行。滑块只改变浏览器里的计算，不改动原始记录。

首次汇总时漏导入首版编号列表，已保留[报错、原件与复算方法](incident/README.md)。

## 读一份设计

- T34 的[六个组](../challenge/groups.json)原样复用。每组只有一名新设计者，同组多个候选都由这一个人负责。组内匿名键从字符串 1 开始。以供水 110 为例，组号 13，匿名键 1。可顺序查阅[估计和计划](records/13/plan.json)、[选样代码](records/13/rank.py)、[拿到的样本](records/13/sample.json)及[判定](records/13/verdict.json)。每人见到的初始材料可以用 [design.py](design.py) 的 material("13") 重建。具体字段见[委托](assignment.md)。
- 版本编号与 [T34](../challenge/README.md) 一致。1 开头为供水，3 开头为棱镜，A 表示首版。末两位 01 至 05 是历史改写，06 至 20 为单项参数变体。版本源码路径见 summary.json 中 studies 的 source，路径相对于 experiments。
- [cases/](cases/) 中每题 pool0 是首次池，pool1 到 pool4 是自判封存之后的四批，stress 只比较采用后果。pairs 按顺序存储种子和 case_id，order 为层内打乱与简单随机抽样共用的随机排列。每池单独打乱，排序并列按原始开局顺序。程序只见 RGB。排序函数每次只收到候选匿名键与第一帧的可见特征。
- [indices/](indices/) 记录按排序划分的 layers 和实际抽中行号。每个子数组对应一层，均按开局行号从小到大给出。weighted 和 naive 使用同一批样本，差别在于加权时分别使用层大小与抽样名额。proportional 每层取五分之一，uniform 使用随机排列首 130 个，top 取排序前 130 个。
- [results/](results/) 含对全部开局的普查。rows 对齐各批 pairs，字段名见 fields。首次池仅抽中部分反馈给设计者。其余结果只供评测。抽样程序见 [census.py](census.py)。设计者在抽取开局前提交设计。
- 在 summary.json 中，每份候选的 pools 保存整池真实值、层统计、事后最优名额 oracle、六种抽样方法的理论误差 risk 和实际抽取的五种可执行估计 draws。win、bias、estimate 是比例差，var、mse 是比例差的平方。汇总 subsets 中 rmse、rms_bias、rms_sd 和 delta 为百分点，pilot 为首次池单次误差。负 delta 表示自定名额加权优于均匀随机。choices 用首轮决定核对后续与压力成绩，不使用事后最优名额。manual_delta 是设计者填报的加权值和精确复算的绝对差。

[锁定清单](lock.json)和[各阶段收据](receipts/)均为本机摘要与时间。没有外部认证。各组依靠独立上下文和分目录指令隔离，无法重建原始模型采样或核查全部访问。

## 回归

[开始前](regression/before.log)与[结束后](regression/after.log)在仓库根目录执行。允许单元测试计时变化。

```sh
set -e
python3 -ISB tools/verify.py
python3 -ISB experiments/transfer/test_lab.py -v
python3 -ISB tools/verify_transfer.py --smoke
python3 -ISB experiments/blind/analyze.py
python3 -ISB experiments/blind/reader.py --check
python3 -ISB experiments/blind/offline.py --host
python3 -ISB experiments/method/analyze.py
python3 -ISB experiments/method/reader.py --check
python3 -ISB experiments/method/check_offline.py --host
python3 -ISB experiments/forecast/test_forecast.py -v
python3 -ISB experiments/forecast/analyze.py
python3 -ISB experiments/forecast/reader.py --check
python3 -ISB experiments/review/test_review.py -v
python3 -ISB experiments/review/score.py
python3 -ISB experiments/review/reader.py --check
python3 -ISB experiments/challenge/test_challenge.py -v
python3 -ISB experiments/challenge/score.py
python3 -ISB experiments/challenge/reader.py --check
```
