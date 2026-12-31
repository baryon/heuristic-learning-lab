# T13 · 从预测矛盾到改变假设范围

[正文](../../docs/15-extension.zh-CN.md) · [逐步排除候选](../../docs/extension.html) · [事前方案](protocol.md) · [完整统计](summary.json)

## 复核

仓库根目录下用 CPython 3.14.4 和标准库运行。先检查归档，再按原程序复算，不更新数据。

```sh
python3 -ISB experiments/extension/test_extension.py -v
python3 -ISB experiments/extension/score.py
python3 -ISB experiments/extension/viewer.py --check
```

第一项逐条检查原始记录、手算反例、状态表与诊断，另用直接穷举核对动态规划的部分结果。第二项重跑作者代码、穷举七步订单、复测长订单、核对八步实验的分歧分布和原模型上界。第三项核对独立网页。

## 交付顺序

同一模型的两个全新上下文，开发者的个人目录最初只有[题面](brief.md)与[第一批记录](first.csv)。共用主机，按任务约束隔离。每次两人都交付后才发下一批材料。各批摘要由 [capture.py](capture.py) 在本地保存，没有外部时间证明。

| 阶段 | B | C |
|---|---|---|
| 首轮猜想 | [依据](record/B/stage1.md) · [预测](record/B/plan1.json) | [依据](record/C/stage1.md) · [预测](record/C/plan1.json) |
| 反馈 | [实测](record/B/result1.csv) 与[追加记录](later.csv) | [实测](record/C/result1.csv) 与[追加记录](later.csv) |
| 第二轮猜想 | [依据](record/B/stage2.md) · [预测](record/B/plan2.json) · [代码](record/B/forecast.py) | [依据](record/C/stage2.md) · [预测](record/C/plan2.json) · [代码](record/C/forecast.py) |
| 反馈 | [实测](record/B/result2.csv) | [实测](record/C/result2.csv) |
| 最终 | [预测与边界](record/B/review.md) · [程序](record/B/skill.py) | [预测与边界](record/C/review.md) · [程序](record/C/skill.py) |

[环境与两批记录](record/lock0.json) → [首次交付](record/lock1.json) → [再次交付](record/lock2.json) → [部署程序](record/lock3.json) → [长订单种子](record/seed.json)。[档案摘要](archive.json)覆盖当前目录除自身和 Python 缓存以外的文件。程序源码经人工查看，计分时在本地进程载入，没有提供沙箱。

## 实验与复算口径

- [环境](world.py)以独立均匀的工具编号生成订单。每条订单、日志或实验都从相同柜序与空历史开始。十条首批记录刻意避开连续两次从后两格取件，十二条追加记录不作筛选。两位开发者每人设计两轮共四条八步实验。每人接触 26 条记录共 186 个位置读数，其中 32 个读数来自自己的干预。
- [计分](score.py)按作者文字说明另写第一轮竞争解释，验证它们与第一批记录及事先预测相符。主解释均为旧机。第二轮直接运行提交的函数，核对预测文件及当时已知的 24 条记录。部署时先执行一次 PROBE，再用真实位置字符串调用 predict。每笔订单重置，核验整条与每个前缀输出是否一致。位置下标和输入中的零都要保留。
- [汇总](summary.json)中的 candidates 为各组证据相容的固定规则数。probes 逐条列出两种预测与实测。first_rival 是按说明复写的首轮竞争解释，primary、rival 是第二轮的两个函数。original、repaired 是最终程序在旧机和维修机上的成绩。correct 统计全部位置都猜对的订单数，hits 统计对的位置数，unseen_correct 和 unseen 去掉两批作业记录及该作者四条实验的前七步。baseline 是旧机规则直接用于维修机。
- [固定规则上界](fixed.py)按每种候选分别做动态规划。状态记录每个真实位置上的工具在预测柜中的位置，以及前次是否从后两格取用。每一步可选的五件工具恰好对应五个真实位置。每个状态保留到此的全部路径数和仍未犯错的路径数。累计命中数在扩展一步时先乘五，再加本步所有命中。保留全部路径可计入前面猜错、后来猜对的位置。遍历 14,400 种规则分别取最大值。
- 两项复核在看到交付后增加。gap8 的第 k 项（从零计）是第二轮两种预测恰好相差 k 位的八步序列数。[状态表搜索](states.py)核对作者提出的有限模型唯一性。对 B 用第二轮实验前的证据，插回位置可以在 0 到取出位置之间任选。对 C 用所有证据，采用作者规定的插回规则。两者均检查两种状态和五个读数构成的 1,024 张二值更新表。
