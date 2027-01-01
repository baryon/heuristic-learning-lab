# T34 · 训练胜出后，主动挑选验证开局

[研究报告](../../docs/36-challenge.zh-CN.md) · [交互比较](../../docs/challenge.html) · [方案](protocol.md) · [完整结果](summary.json)

## 复核

仓库根目录内运行以下命令。原环境为 Linux x86-64、Python 3.14.4、libseccomp。只运行可信的本地程序，复算不需要网络或模型。原 RGB 进程每步时限两秒，全量复核运行 16 个并行进程，资源紧张时先复算统计。

```sh
python3 -ISB experiments/challenge/test_challenge.py -v
python3 -ISB experiments/challenge/score.py
python3 -ISB experiments/challenge/score.py --full
python3 -ISB experiments/challenge/reader.py --check
```

[计分脚本](score.py)核对时间顺序、文件摘要、入选条件、开局去重、主动评审的排序及实际选样、逐批评分与最终汇总。--full 在此基础上原样运行所有版本，逐局核对胜负、分数、步数与轨迹摘要，忽略实际耗时和宿主隔离标记差异。每个批次的轨迹摘要包含画面、动作及说明。去掉 reader.py 的 --check 可重建离线图表。

## 查找一个完整的实验

1. [锁定清单](lock.json)与[源码列表](variants.py)指定程序来源及参数变化，T32 的锁继续核对裁判和执行器。供水代号 1，棱镜代号 3。A 为 T31 原首版。各题 01 至 04 是 T31 两种方法的各两轮，05 是 T32 的 B，06 至 20 是[本轮变体](variants/)。例如 106 代表供水首个参数变体。[分组表](groups.json)列出所有晋级版。summary.json 中 train 还含未晋级记录。
2. 以 106 为例，它在第 11 组排首位。当时的匿名编号为字符串 1。[分配](records/11/arms.json)中 11D 抽到主动组。查看其[初评](records/11D/first.json)、[选样代码](records/11D/rank.py)、[实际索引](records/11/selection.json)与[复评](records/11D/last.json)。[评审说明](assignment.md)约定了可见信息。评审并未看到候选来源或本轮正式编号。
3. [调度脚本](trial.py)的 packet("11") 可从归档重建初评文件，extra("11","active") 与 extra("11","random") 可重建两种追加反馈。每组三人抽签之前交付同样的材料。脚本中 scenes 只解码开局 RGB。排序函数在原本的受限工作进程中处理固定大小、只含候选匿名键和公开特征的 JSON 帧。未把原始布局或种子传入。
4. [开局](cases/)按题和阶段归档。每题有 100 局训练、三个各 650 局的筛选池、十批各 300 局的标准测试及 300 局压力测试。pool1 属于该题第一组。所有索引均从零开始。候选在主动和随机样本各跑 130 局，相应的 A 单独重跑，重叠项另计执行。相同题目的全部晋级版共用标准和压力测试开局。
5. [逐局结果](results/) 中训练与最终测试的 rows 与对应 pairs 顺序一致。主动和随机结果的 index 指向对应池的开局行，文件名带 -A 的是在相同子集上运行的 A。fields 指定列序。gains 为 A 败、改写胜，losses 为 A 胜、改写败，score 为总分差。better 和 equal 按整批比较胜局数后再比较总分。score_down 统计所有降分的行。
6. 汇总的 studies 逐版保留评审对应关系、概率、阈值、模型选择与样本统计。strata 中 top 和 rest 来自将主动规则用于 3,000 个新开局。hit 仅表示反例数达到评审登记的 limit，评审可能还设定了方向等附加条件。primary.contributions 按晋级版数量加权，合计为主差值。subsets 分别列全体、历史改写与单项变体。choices 中 active、random 只按该样本的实际战绩决定，带 first、last 后缀的规则使用评审给出的概率。

[时间与摘要](receipts/)保存在本机，没有外部时间认证。三人使用不同上下文，靠指令和分目录隔离，同主机同模型。归档不能证明所有评审期访问，也不能重现模型采样。

## 已有能力

[开始前](regression/before.log)与[结束后](regression/after.log)均在仓库根目录执行。允许测试运行时间变化。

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
```
