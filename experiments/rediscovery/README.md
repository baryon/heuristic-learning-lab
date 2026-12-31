# T22 · 从一笔反例重新发现逐件计数

[研究报告](../../docs/24-rediscovery.zh-CN.md) · [逐批回放](../../docs/rediscovery.html) · [事前约定](protocol.md) · [逐组统计](summary.json)

## 复核

在仓库根目录运行。依赖 T20 和 T21 原始档案。环境为 Linux 与 CPython 3.14.4 标准库。复核命令保留原始记录。本地直接执行提交代码，无安全沙箱。每次推理限时两秒，慢机器可调整并发数。

```sh
python3 -ISB experiments/rediscovery/test_rediscovery.py -v
python3 -ISB experiments/rediscovery/explanations.py
python3 -ISB experiments/rediscovery/score.py
python3 -ISB experiments/rediscovery/rotation.py
python3 -ISB experiments/rediscovery/comparison.py
python3 -ISB experiments/rediscovery/forced.py rerun --jobs 8
python3 -ISB experiments/rediscovery/viewer.py --check
python3 -ISB experiments/rediscovery/runner.py rerun --jobs 8
```

## 证据与交付时间线

[初始清单](record/lock0.json)封存[题面](brief.md)、[事前方案](protocol.md)、[模拟器与交付程序](stages.py)、失败材料和上轮依赖。沿用 T20 原作者的独立上下文，各自在个人目录收到旧程序、旧题面、新题面和失败记录。依靠指令隔离，共享机器。未提供 T21 研究者的诊断、机制范围或成绩。两人来自同一模型。

两位作者提交后直接执行代码取得两项实验预报，先[封存](record/lock1.json)再给出[实测回执](record/receipt.json)。第二阶段两份代码和[运行器](runner.py)一同[锁定](record/lock2.json)，再抽取[作业种子](record/seed.json)。时间与文件摘要来自本机，未作外部预注册。

| 作者 | 失败输入 | 两种解释 | 实验预测 | 实测 | 完整修订 |
|---|---|---|---|---|---|
| B | [失败记录](record/B/failure.json) | [函数](record/B/hypotheses.py) · [推断](record/B/stage1.md) | [计划](record/B/plan.json) · [预报](record/B/claims.json) | [反馈](record/B/response.json) | [程序](record/B/skill.py) · [自检说明](record/B/review.md) |
| C | [失败记录](record/C/failure.json) | [函数](record/C/hypotheses.py) · [推断](record/C/stage1.md) | [计划](record/C/plan.json) · [预报](record/C/claims.json) | [反馈](record/C/response.json) | [程序](record/C/skill.py) · [自检说明](record/C/review.md) |

## 追加比较

[追加方案](supplement.md)在查看作者开发中代码及已知 T21 结果后、抽样前[锁定](record/supplement.json)。[固定路径](forced.py)取五条 T21 轮换实验，直接将所有实测与原作业交给新程序，在余额为零时作出[最后判断](record/fixed.json.gz)并[预测订单](record/fixed_predictions.json.gz)。[比较脚本](comparison.py)核对固定与自选的[逐组得失](fixed_summary.json)。此文件的 wins 表示固定单独正确，losses 表示自选单独正确。只比较 60 步分组。[分辨力检查](rotation.py)另列只用这五条实测时，各设置在 46 种及 7,776 组中的相容情况。

## 数据口径

- 每种机制用五个数字依次表示工具 0 至 4 的上限。0 表示累计。每条取件串从 01234 重置。初始作业为按 T20 方法抽取的前三批，每批 24 条八步订单。每个程序只收到本台可见记录与取件余额。单件组 5 种，旧机组 6 种，组合组 25 种，迁移组 10 种。
- record 中 phase 与 answers 文件按调用轮次从 0 编号，gzip 解压后是 JSON。键依次为作者、批次、设置和预算。phase 记录每台程序提交的 reject、model、certain、test 及在已知记录上的预测 past。模型每次都独立序列化，预测器另行载入。answers 只包含实际执行的取件读数。锁定整轮决定后才产生读数，终稿由空串停止。完全相同的作者与输入复用结果。时间和摘要见同名 lock 文件。
- 所有终稿封存后才抽取[评分种子](record/orders.json)。[终稿预测](record/predictions.json.gz)每项连续拼接 612 串十二位读数，先是 512 笔随机订单，再是上限 1 至 5 每组 20 笔定向订单。最后 20 笔沿用 T21 的有序工具对。终稿模型在独立载入和 JSON 往返后预测，每笔检查所有前缀。相同作者、相同模型共用取件预测。
- [统计脚本](score.py)中的 n 是案例数，claims 是包含停止在内的推理次数，cost 是实际总取件数。fit 表示终稿重放全部可见记录正确的案例数，error 表示执行或输出无效。reject 每次按当时证据核验。fp 是旧模型仍相容却报告全部失效的次数，fn 是已无相容旧模型却未报告的次数，bad_reject 还计无效输出。refuted 是终稿证据足以排除旧家族的案例数，reported 是程序终稿报告排除的案例数。
- unique 表示终稿在 46 种评测设置中只剩一项。certain 为终稿自报确信。unsupported 为自报确信但仍有其他相容的测试设置。100 条定向订单可将 46 种设置两两区分。wrong_sure 为自报确信却实际有评分错误的案例，wrong_replay_sure 另查历史回放。perfect 要求全部 612 笔正确。random、directed、focus 分别是均匀、全部定向和最后 20 笔定向命中数。主组 base 为 T21 旧程序在相同 20 笔订单上的结果，wins 和 losses 是新程序单独正确和单独错误的订单数。
- [解释比较](explanations.py)为事后分析。在每件工具 6 种可能上限的组合中核验两位作者的实验。不同参数可能行为相同，不能把参数组数当作独立机制数。交叉预报是事后在另一人的实验上执行已封存函数。
- [文件摘要](archive.json)覆盖本目录除自身和 Python 缓存外的文件。
