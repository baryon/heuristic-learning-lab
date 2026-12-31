# T14 · 八台未知设备

[正文](../../docs/16-fleet.zh-CN.md) · [交互回放](../../docs/fleet.html) · [事前方案](protocol.md) · [统计](summary.json)

## 复核

从仓库根目录运行。参考环境为 CPython 3.14.4，只用标准库。程序直接加载经查看的作者源码，不提供安全沙箱。

```sh
python3 -ISB experiments/fleet/test_fleet.py -v
python3 -ISB experiments/fleet/score.py
python3 -ISB experiments/fleet/viewer.py --check
```

第一项按工具到位置的映射独立重放规则，核对作业、实验和计数。第二项运行两份初稿中的两种解释及终稿，复算每台设备的七步总体与长订单。第三项核对离线网页。三个命令均保留存档。

## 实验顺序

[题面](brief.md)与[初始日志](logs.csv)是两位开发者各自目录中最初仅有的材料。来自同一模型的新上下文，按指令隔离，共享机器。作业在 [world.py](world.py) 中一次均匀抽取。[本地封存脚本](capture.py)使用独占写入和本地时间。它不提供外部预注册或时间证明。

| 作者 | 初稿与拟做的实验 | 实验预测与反馈 | 终稿 |
|---|---|---|---|
| B | [依据](record/B/stage1.md) · [函数](record/B/guess.py) · [计划](record/B/plan.json) | [封存预测](record/B/forecasts.json) · [读数](record/B/result.csv) | [程序](record/B/skill.py) · [决定](record/B/actions.json) · [预估](record/B/review.md) |
| C | [依据](record/C/stage1.md) · [函数](record/C/guess.py) · [计划](record/C/plan.json) | [封存预测](record/C/forecasts.json) · [读数](record/C/result.csv) | [程序](record/C/skill.py) · [决定](record/C/actions.json) · [预估](record/C/review.md) |

[开发前清单](record/lock0.json)含[设备和种子](record/factory.json)与 T13 的[候选枚举](../extension/fixed.py)。[首次交付](record/lock1.json)锁定后才给各自的实验读数。[终稿](record/lock2.json)锁定后才抽取[长订单种子](record/seed.json)。[档案摘要](archive.json)覆盖本目录中除自身与 Python 缓存以外的文件。开发者 B、C 和设备字母是两套不同编号。

## 字段

- units 按设备列出真实机制 kind 和正确维护决策 action。fixed 为与最初十条作业相容的固定重排数。default 表示其中是否有默认程序。baseline 是不做修改的成绩。
- 各作者的 before、after 分别是主预测与终稿的维护决策。keep 沿用默认，refit 在旧范围内重新校准，extend 扩大范围。remaining 纳入该作者的实验后重算。discriminates 表示两种解释都符合原日志，且至少在一条所选实验上预测不一致。tests 中的 gap 是两种预测相差的位置数。
- primary、rival、final 分别为首稿主解释、竞争解释和终稿。fit、probe_fit 是整条命中的作业、实验数。short 穷举 78,125 条七步订单，long 为共同抽取的 2,048 条 32 步订单。correct 是整单正确数，hits 是单个位置的命中数。unseen_correct 和 unseen 排除了本机十条作业及该作者在本机做过的七步以上实验的七步前缀。first_error 是按运行顺序找到的首条失败，网页用它演示反例。
- summary 对每个作者的初稿主解释和终稿分别计数。actions 是决定正确的台数。false_alarm 是正常设备中未声明保留的台数，changed_normal 是在七步订单上至少有一处实际预测变化的正常设备数。两者分开核对。
