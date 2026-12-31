# 从一个 5 KB 挑战到可执行 Skill

这份索引按实验顺序整理公开资料、研究问题、方法选择、运行证据和结论。记录日期为 2026 年 12 月 31 日。凡是复核已有记录、事后补做的对照及尚未实现的计划，均与新实验分开。

## 01　核对说法与任务

[最初的挑战](https://x.com/Trinkle23897/status/2137792253796175998)要求用小程序模仿机器人演示。[首批汇总](https://x.com/Trinkle23897/status/2138156935421755597)列出六人，[后续补充](https://x.com/Trinkle23897/status/2138187184964256041)再列三人。最初的问题是几千字节的程序能否实现相似的可见行为。比较各仓库后发现，硬件、标定、传感器、预先提供的状态、计分边界和覆盖的动作不统一。因此保留各自的分母，不合并排行。

- [九份提交及原始出处](investigation.zh-CN.md)
- [INTACT-Zero 真机项目](https://roboparty.github.io/INTACT-Zero/)
- [启发式学习文章](https://trinkle23897.github.io/beating-neural-nets/)与[作者代码](https://github.com/Trinkle23897/beating-neural-nets)

## 02　挑一个可分别改变输入与假设的系统

选择 [myjepa 固定版本](https://github.com/HaochenZhao/myjepa/tree/e95d4ab2b841a7b1eec80c48d42be0c1657407fc)。它公开了传感器、视觉算法、评分器与样本生成规则。先对照[上游测试配置](https://github.com/HaochenZhao/myjepa/blob/e95d4ab2b841a7b1eec80c48d42be0c1657407fc/reports/rgb/rgb-test-1798549088498491896/config.json)核对 22 份文件，再[回放各项首例](../experiments/camera/reference_first.jsonl)。这五次回放不计入新实验。

如果问题来自错误的坐标换算，那么平移相机但保留旧参数时应出现更多失败，保持新机位再提供正确坐标时应恢复。为此保留同一批开局和原评分器，比较 0、+2、+5、−5 毫米及 +5 毫米更新标定五组条件。正负方向有相似退化，重新标定恢复到 250/250。该控制程序没有自行推断新机位。

- [设置与版本](../experiments/camera/paired_plan.json) · [执行脚本](../experiments/camera/camera_test.py) · [汇总](../experiments/camera/summary.csv)
- [可筛选逐轮记录](../experiments/camera/trials.csv) · [详细日志](../experiments/camera/paired.jsonl) · [重跑说明](../experiments/camera/README.md)

## 03　把开发与执行拆开

第二个研究问题是怎样让模型在开发阶段写程序，在执行阶段只由程序决定每一步。实现两个独立的[策略包](../.agents/skills/)，引擎输出可见图像，独立的 Python 工作进程按固定模板识别棋盘，再交给策略函数选择动作。使用固定主题是为了使原型可重复。系统没有验证跨主题鲁棒性，也不能直接控制任意第三方游戏。

把[信号探测](../replays/signal/episodes.json)与[航道拼合](../replays/drift/episodes.json)的帧输入新进程，分别重算并比对 135 与 800 个动作。回放按记录绘制，实际推理脚本与显示分离。[操作说明](game-guide.zh-CN.md)列出入口、参数和验证边界。

## 04　分辨信息不足与推理失误

信号探测的局部对照在完整策略之后补做。第 4 号开发开局表明联合考虑约束可以避免失误。第 3 号开局则在最后一步只剩互斥的等可能布局。为了避免把不可区分的终局混同为算法缺陷，分开评测随机布局、高密度布局与独立规则认证可解的布局。

三组共 3,000 个不同布局。可解组来自独立筛查的 1,528 个样本，筛查未通过的布局不自动归为必猜。两组 8 隐患的总计 2,000 局另经 RGB 工作进程验证，26,477 个动作后的胜负与表格一致。完整实验见[游戏分析](games.zh-CN.md)和[逐局分数](../signal_results.csv)。

## 05　让失败反馈产生候选代码

航道拼合首版在开发集的三个失败开局中都堆至顶层。由此提出两个改动，分别惩罚整体堆高和局部窄谷。两者单独和组合均保留。仅增加高度惩罚从 97 胜降到 95 胜，组合版开发局全过。在 300 个新开局上，净增 15 胜，其中包含 6 个新引入的失败。保留首版和被淘汰版本，方便排查退步。

- [假设和判定规则](../research/experiment.md) · [首版](../research/drift_v0.py) · [A](../research/drift_A.py) · [B](../research/drift_B.py) · [C](../research/drift_C.py)
- [比较脚本](../research/improve.py) · [选择结果](../research/selection.json) · [开发与新开局配对记录](../research/drift_results.csv)

## 06　复核结果，再决定下一次研究

[统一检查脚本](../tools/verify.py)先复核已保存的结果。加上 `--full` 后，它在临时目录中对游戏重新评分、运行 RGB 检查、重建落块候选并对照表格，不覆盖实验原件。这个选项不重新求解物理仿真。

目前证据支持在已定义的环境中将经验写入可执行程序。要验证通用的自动生成器，还需在隔离的新任务中，从空目录开始，记录智能体产生候选的时间、代价和选择过程。为此保留了[下一阶段研究任务书](../prompts/Codex_Heuristic_Learning_Skill_Lab.md)。其中的跨任务生成、封存与压力测试均是后续目标。

## 07　锁定生成器后换题

在空目录中用同一套脚本依次完成巡灯和装架。策略只看 RGB，开发阶段由 Codex 根据训练反馈写候选。第一题后锁定公共代码，第二题未改动。巡灯在 300 个新开局上净增 30 胜，装架净增 139 胜。追加的 1,000 个装架序列用来区分两次改动各自的贡献。

- [事前约定](decisions/transfer.md) · [装架协议](decisions/racks.md) · [追加对照方案](decisions/racks-ablation.md)
- [研究报告与复核方法](research/transfer.zh-CN.md) · [逐局归档](../experiments/transfer/) · [生成器使用说明](../.agents/skills/learn-observable-task/SKILL.md)

两项任务均由同一会话设计和求解。下一步需要独立作者提供只公开观察与动作契约的任务，检查在没有出题经验的条件下能否复用这一流程。

## 08　检查定版策略失去了哪些胜局

[研究复盘](03-skill-learning-review.zh-CN.md)按三个版本在同一开局中的胜负重新划分了装架的追加对照。标准组中，V2 相对 V1 丢掉的 73 局包括 V0 原本能赢的 19 局和 V1 救回的 54 局。压力组的 18 次退步相应分为 7 局和 11 局。[验证程序](../tools/verify_transfer.py)直接从归档表重算这些数字。复核未调整已定版的策略，也没有把重跑计为新的开发轮次。

## 09　从归纳偏置到可以被推翻的预测

2026 年 12 月 31 日。阅读 Eric Xu 的[原帖](https://x.com/xleaps/status/2138473442848411762)和[全文镜像](https://teapawt.net/xleaps/article/2138473442848411762)，并将文中的转笔假设与翁家翌公开的开发任务书、控制函数和 CPU 评测器逐项对照。[第四篇研究正文](04-inductive-bias.zh-CN.md)列出上游版本、研究出处、尚未核实的材料与后续实验。

- [函数测试](../experiments/pen-policy/)比较两个 365 字节文件。两份动作表中 62 个目标角不同。反向测试分别检查常规网格和人工分界输入。没有把函数调用计作物理仿真。
- [先验交叉对照](../experiments/inductive-bias/)保持装架的读图和搜索规则，改变初始权重。两组各 1,000 个开局，六版共 12,000 次运行。标准组和压力组的同支持集比较分别净增 39 和 2 胜。
- [离线选择](../experiments/prior-selection/)复用这批逐局表。每批看过 20 局开发胜负再从六个候选里选择，两组均未稳定超过等权版本。
- [单比特反馈对照](../experiments/feedback-bit/)随后另取 2,800 个开局，四个程序共运行 11,200 次。选择器只得到开发局的胜负或第 13 帧是否出现。用同一评价批检查开发分布切换，另做事后固定策略比较。两轮共 4,800 个新开局，均与 T1 的 1,660 个装架序列排重。完整重跑的分数、回退或帧数均与归档一致。

以上设计只在本地事先写下，未做外部预注册。诊断方法由研究者给出，选版使用已记录结果。没有把固定候选间的选择计作新一轮模型生成，亦未据此改变已交付的求解程序。

## 10　把额外改写和训练反馈分开

用同一首版和六个独立开发上下文，对比不改写、只依据规则改写和可看训练反馈三组。标准新开局上，C 相对 B 平均少用 5.89 步，压力组少用 2.65 步。所有训练局均成功，因此只能检验对较慢轨迹提供反馈的效果。完整数据与限制见[T2 研究复盘](04-feedback-comparison.zh-CN.md)、[事前约定](../experiments/feedback/protocol.md)和[逐局结果](../experiments/feedback/results/)。

## 11　用真实败局检验反馈

六份首版在独立校准组的合计胜率为 58.06%。每份首版分别交给两个新开发者，改写两轮，只有 C 看到训练败局。封存 30 份程序后，另抽 300 张标准图和 100 张压力图。C 相对 B 的胜率差分别为 +2.17 和 −1.67 个百分点。按已知直行概率复查，C 的平均动作价值损失在两组都较小。实际胜负仍有较大波动，且败局给出了额外的侧滑信息。

[T3 研究复盘](05-failure-feedback.zh-CN.md) · [事前约定](../experiments/failure/protocol.md) · [附加诊断方案](decisions/failure-diagnostic.md) · [逐局结果](../experiments/failure/results/) · [三栏回放](ice-comparison.html)

## 12　让求解者自行设计区分实验

出题者先锁定四轨分拣任务和两个对照。两个空白上下文各自面对相同的 32 条历史、两轮各 12 次台架查询和 12 条试运行记录。双方独立提出并检验了初始规律，也都从带误记的试运行中辨认出条件性变化。每个版本封存后才抽对应运行样本。

300 个配对区块中，两位求解者针对已见规律的修订均提高了后段命中率，面对另一种变化均略有退步。两个开发者使用相同模型和相同反馈条件。按输入条件拆分陌生变化下的净损失属于事后分析。

[第六篇研究复盘](06-outer-loop.zh-CN.md) · [协议](../experiments/outer/protocol.md) · [提交与结果](../experiments/outer/record/) · [复算说明](../experiments/outer/README.md) · [交互回放](outer-loop.html)

## 13　把停产实验的成本算进得分

两份独立开发的程序各自选择何时实验、测试哪个输入。每次实验占用一件工件，少一次生产得分机会。等量互换对照交换两条独立生产线上的查询时刻，测试内容和行动仍按本线的历史生成。稀疏反馈时两者都超过互换，但与不查相比只有一份净得分提高。两名开发者均按固定四次写下预测，抽样前保留原两次定时对照并单独增加定时四次。按短暂故障前、中、后拆分得分属于事后分析。

[第七篇研究报告](07-query-timing.zh-CN.md) · [主方案](../experiments/timing/protocol.md) · [补充说明](../experiments/timing/supplement.md) · [逐流数据](../experiments/timing/record/) · [回放](query-timing.html)

## 14　给故障安排两种结局

每对生产线在分叉前共享完整历史，一条恢复，另一条持续故障。保留 T5 原程序，在台架确证故障后用同一控制器比较一次或两次反证、是否允许定时复查。原始程序 4,096 条流重跑一致。复查有助于弥补高门槛带来的损失，未能稳定超过原版。

[第八篇研究报告](08-reversion.zh-CN.md) · [方案](../experiments/reversion/protocol.md) · [复算](../experiments/reversion/README.md) · [交互回放](reversion.html)
