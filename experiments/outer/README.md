# T4 实验档案 · 四轨分拣器

[研究正文](../../docs/06-outer-loop.zh-CN.md) · [逐步回放](../../docs/outer-loop.html) · [事前约定](protocol.md) · [封存前的公开材料](public/) · [统计结果](summary.json)

## 如何复核

在仓库根目录运行，使用 Python 标准库。采集环境为 Linux x86-64、CPython 3.14.4。逐步重跑调用仓库中 T1 的 [工作进程限制](../../.agents/skills/learn-observable-task/scripts/worker.py)，不访问网络，无需模型。

```sh
python3 -ISB experiments/outer/test_outer.py -v
python3 -ISB experiments/outer/score.py
python3 -ISB experiments/outer/breakdown.py
python3 -ISB experiments/outer/viewer.py --check
python3 -ISB experiments/outer/run.py rerun
```

这些命令核对实验约束、交稿顺序、查询预测、盲测成绩、事后分析与回放。最后一条会按归档种子重新运行试运行、盲测和 256 个首步输入，逐行比对实际动作和报警。重跑使用已交付的代码，无法复现两位开发者的独立创作过程。若只看回放，直接在本地浏览器打开 HTML 即可。页面内嵌全部留出流，解读和界面里的标准出口只在实验结束后提供。

## 证据从哪里来

- [公开的开发说明](public/brief.md)和[最初 32 条历史](public/history.csv)是两名求解者的全部起始信息。协调者出题并负责调度，两名求解者使用未继承对话的独立上下文，收到相同指令。开发期间不能读仓库其他位置。物理主机与文件系统共享，这个边界依赖指令遵守。私有机制和程序在研究后随档公开，不宜用本目录直接对知情求解者再做盲测。
- [开始记录](record/start.json)在分发任务前保存题面、环境、对照、实验设计和历史的摘要。[收取脚本](collect.py)先复制每轮提交并写入 stage 记录，随后才生成对应 csv。四个阶段依次为第一轮预测、初版程序、第二轮预测、修订程序。每次继续时仅提供新材料和阶段指令。记录含本地 UTC 时间戳与文件摘要，未做外部预注册。
- 第一轮分别是 B 的[预测](record/B-plan1.json)、[台架结果](record/B-answer1.csv)、[复核](record/B-review1.md)、[初版](programs/B-v1.py)和 C 的[预测](record/C-plan1.json)、[台架结果](record/C-answer1.csv)、[复核](record/C-review1.md)、[初版](programs/C-v1.py)。h 与 r 是提交时的主要及竞争预测，y 是后发的无噪声台架结果。
- [首版封存与试运行种子](record/pilot.json)。开发者分别收到 [B 实际经历](record/B-pilot.csv)与 [C 实际经历](record/C-pilot.csv)，y 为可能误记的验收值。两位可对这些资料做离线分析，不会收到裁判标签。分拣动作不影响下一件的读数。
- 第二轮分别是 B 的[预测](record/B-plan2.json)、[台架结果](record/B-answer2.csv)、[复核](record/B-review2.md)、[修订](programs/B-v2.py)和 C 的[预测](record/C-plan2.json)、[台架结果](record/C-answer2.csv)、[复核](record/C-review2.md)、[修订](programs/C-v2.py)。复查均针对各自选定的设备末态。双方把旧式放在 h 栏，新式放在 r 栏。
- [最终封存与盲测种子](record/test.json)、[出题器](private/world.py)、[固定与选版参照](private/reference.py)。运行程序只见当步四元组，先发动作，收到 y 后才能报警。[通道](channel.py)为每份源码单独开解释器，每条运行流建立一个新实例，程序只保留实例状态。首帧进程等待上限为 5 秒，单次响应限 2 秒。题面每流 50 毫秒是性能目标，没有按它筛除实现。
- [逐流档案](record/)中 test-*.csv 每行对应一个设备，actions 和 alarms 是按时间排列的等长字符串，须保留前导零。由种子与 stream 编号可还原读数和误记。grid-*.csv 为新建实例的单步测验，编号为输入。每个测试区块上的四种条件和所有版本成对共享随机性。试运行与盲测编号仅在各自数据集内有效。
- [计分脚本](score.py)按事前单位求均值，程序无作答时计错。主要差值使用 10,000 次按区块重采样。分情境的单独区间和[两种触发条件重叠处的分析](breakdown.py)是在看到主要成绩后增加的描述，未校正多重比较。[档案摘要](archive.json)也包含调用的 T1 模块。网页和研究文章位于档案目录之外，网页另作逐字节复核。
