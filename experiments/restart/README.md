# T12 · 在误记和真实变化之间决定何时重启实验

[研究正文](../../docs/14-restart.zh-CN.md) · [逐日回放](../../docs/restart.html) · [事前方案](protocol.md) · [汇总表](summary.json)

## 从仓库根目录复核

```sh
python3 -ISB experiments/restart/test_restart.py -v
python3 -ISB experiments/restart/score.py
python3 -ISB experiments/restart/viewer.py --check
python3 -ISB experiments/restart/run.py rerun --jobs 8
```

原始环境为 Linux x86-64、CPython 3.14.4，只使用标准库。四项分别检查柜序与切换、重新计分、比较离线网页、重跑全部作者程序及对照。可按机器负载调整并发数。重跑核对逐日决策，所有命令保留原档案。

## 交付与抽样

T11 两位作者各自在上一轮独立上下文继续开发，未收到彼此提交或正式测试成绩。可以查看自己的原代码、原说明和[新题面](brief.md)，允许自造输入。开发隔离依靠任务约束，时间与摘要为本地记录。模型只参与开发。

| 作者 | 初始校准程序 | 新监测程序 | 作者说明 |
|---|---|---|---|
| B | [原程序](../stopping/programs/B.py) | [监测程序](programs/B.py) | [预测与依据](record/B-report.md) |
| C | [原程序](../stopping/programs/C.py) | [监测程序](programs/C.py) | [预测与依据](record/C-report.md) |

[开发前清单](record/lock.json)记录题面、[条件与采样分布](world.py)、T11 两份程序及校准档案等依赖。[交付封存](record/freeze.json)加入作者的新程序、说明、[调度程序](run.py)和[执行进程](channel.py)。随后才抽取[测试种子](record/seeds.json)。程序在独立工作进程内执行，每台设备重新实例化。给程序的输入限初始规则、日期、可见日志、当日已做的准确实验和剩余额度。

## 记录

- [原始 CSV](record/) 按作者、日志条件、情境分文件。noisy 为普通日志可能误记，clean 为在相同设备、相同日期去掉所有误记。stable 表示不变，hot 表示只改变取件分布，single 表示只换一个深位置的放回规则，both 表示两个都换，return 表示两个都换后又恢复。每天免费日志、收费实验与隐藏评分订单互相独立重置。每条日志出错概率 1/12，若出错只改动其中一个位次的读数。
- i 是从零开始的种子索引。decisions 每十个字符为当天提交的规则。tests 和 answers 按斜杠分隔 20 天，依次记录实际收费实验和准确位置，空段表示未实验。保留所有前导零。status 为运行状态。日志和隐藏订单从种子还原。真实设备编号与评分不传给监测程序。
- auto 为自主方案，passive 使用同一程序且可用额度恒为零。hold 保持初始规则。trigger 始终用最近一次判定与日志对照，遇到矛盾就从头运行该作者的 T11 校准，完成才更新规则。调度器用 T11 真实轨迹还原从读数前缀到下一件工具的映射，只按当日已经收到的准确读数查询。单元测试穷举这些分支。计分端再独立检查实际工具、读数和预算截断时的判定。
- [计分脚本](score.py)用独立的柜序重放实现，核对正式取件和不同情境下切换前的历史。total 是 160 台合计净得分，cost 为合计收费取件次数，tested 是发生过收费实验的台数，starts 是实验天数之和。correct_days 统计提交的两个排列均正确的天数。every_day 为全程都正确的台数。实际操作得分取决于当天隐藏订单的八个位置，规则没有完全识别也可能得满分。
- changed 只统计变化期间。cost 和 correct 分别按首次收费实验和首次完整规则正确统计，median 只在有该事件的样本里取中位数，当天为零，miss 单列。recovered 是恢复后相同的统计。conditional 只看恢复前一日确实交出了新规则的样本。before 是变动前的收费总次数。
- effects 均为自主减对应对照。net 为合计净得分差。extra_cost 是合计新增收费实验数。gross 是扣费之前的合计命中差，等于 net 加 extra_cost。[档案摘要](archive.json)覆盖本目录中除自身与 Python 缓存外的文件，跨轮依赖按开发前清单核对。
