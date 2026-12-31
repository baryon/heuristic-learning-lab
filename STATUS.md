# 迁移研究进度

2026-12-31 18:34 JST。在空白临时工作区启动实验，完成后并回原仓库。原仓库 509c613 的 `python3 -ISB tools/verify.py --full` 已通过。未改动现有游戏、策略与成绩。下一步按[预先约定](docs/decisions/transfer.md)写运行器和第一项任务。此会话已读原仓库的说明、研究日志、任务书和两款引擎接口，未读取原策略源码。

18:40 JST。巡灯 V1 达到训练全胜，提前结束候选生成。验证 91→100，新局 270→300，压力 81→100。已保存 [生成器摘要](experiments/transfer/generator-lock.json)，包括任务无关脚本、模板和说明。准备第二题。

18:43 JST。装架 V1、V2 均通过晋级，达到两轮预算。定版 V2 在新局从 V0 的 28/300 提升到 167/300，压力组从 11/100 提升到 42/100。定版后另立独立对照，三版共测 1,000 个新序列。

18:49 JST。所有实验并回仓库。两个导出包均在空目录运行成功。重跑 6,680 条正式实验记录，一致。追加对照显示标准组避免单格带来 165 个净胜，估计组合再净增 57 胜，同时损失 73 局。[完整研究报告、复盘与运行命令](docs/research/transfer.zh-CN.md)。

本轮已结束。使用 `python3 -ISB tools/verify_transfer.py --smoke` 复算并检查导出包，`--full` 重跑原开局。保留 [巡灯 V1](.agents/skills/play-beacons/) 与 [装架 V2](.agents/skills/play-racks/)。历史版本在各任务的 study/versions/ 下。后续应由独立作者提供未知任务，在新实验目录中测试。当前会话未验证独立宿主上的 Skill 发现和完整系统隔离。

18:56 JST。同步远端 8850bf3 后复核了首轮及 T1。两套导出包的 20 局均与导出前源码逐帧相同，复算 369 步一致。见[第三篇研究复盘](docs/03-skill-learning-review.zh-CN.md)。下一步需要隔离出题和求解，并加入相同预算、不读训练失败的对照，才能估计反馈本身带来的增益。T1 在此结束。

2026-12-31 · [归纳偏置追加研究](docs/04-inductive-bias.zh-CN.md)。已核对两份转笔控制函数，并在装架的 4,800 个新序列上完成 23,200 次策略运行和重跑复核。运行 `python3 -ISB experiments/inductive-bias/run.py`、`python3 -ISB experiments/prior-selection/select_prior.py`、`python3 -ISB experiments/feedback-bit/check.py` 可复算。原有 Skill 保持不变。仍待独立出题与求解，验证生成器能否自行提出诊断信号并发现它何时失效。

## T2 · 三组对比已完成

[研究复盘](docs/04-feedback-comparison.zh-CN.md) · [交互图](docs/feedback-comparison.html) · [档案与复算](experiments/feedback/README.md)

标准组中，一次生成、只看规则改两轮、带训练反馈改两轮分别平均用 91.95、70.42、64.53 步。三对开发方向相同，跨开发的双侧符号检验 p = 0.25。训练集全部完成，提供给 C 的是最慢局。重跑 4,100 条轨迹一致。仅复核汇总可执行 `python3 -ISB experiments/feedback/report.py`。

## T3 · 真实败局反馈的六对比较已完成

[研究复盘](docs/05-failure-feedback.zh-CN.md) · [三栏回放](docs/ice-comparison.html) · [档案与复算](experiments/failure/README.md)

随机冰湖的标准组中，A、B、C 胜率分别为 61.78%、61.67%、63.83%。C 相对 B 救回 149 局、丢掉 110 局，净增 39 胜。压力组净少 10 胜。两组胜率差的 95% 区间都包含零。9,720 局按原种子重跑一致。可执行 `python3 -ISB experiments/failure/report.py` 复核。T3 留下的一个问题是，控制可见的转移次数后，看败局与看随机轨迹有何区别。
