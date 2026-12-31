# T20 · 按预测长度决定实验预算

[研究报告](../../docs/22-horizon.zh-CN.md) · [对照回放](../../docs/horizon.html) · [事前约定](protocol.md) · [逐组统计](summary.json)

## 复核

在仓库根目录使用 CPython 3.14.4 和 Linux。只依赖标准库。复核命令不改实验档案。trial.py 直接执行两份程序，单次限时两秒，未提供安全沙箱。

```sh
python3 -ISB experiments/horizon/test_horizon.py -v
python3 -ISB experiments/horizon/score.py
python3 -ISB experiments/horizon/viewer.py --check
python3 -ISB experiments/horizon/trial.py rerun --jobs 8
```

[题面](brief.md)、[协议](protocol.md)、[模拟器](world.py)与[封存工具](seal.py)先[锁定](record/lock0.json)。沿用 T18 两位原作者的独立上下文，各自只收到本次题面。个人目录分开，依赖指令隔离，共享主机。两位作者已有计数上限相关经验。两个上下文来自同一模型。以下两份提交连同[运行器](trial.py)与[核验逻辑](audit.py)一同[封存](record/lock1.json)，之后才抽取[作业种子](record/seed.json)。时间与摘要只用于本地顺序复核。

| 程序 | 决策代码 | 方法和自检 |
|---|---|---|
| B | [plan.py](record/B/plan.py) | [说明](record/B/note.md) |
| C | [plan.py](record/C/plan.py) | [说明](record/C/note.md) |

## 原始记录与计算

[初次判断](record/plan0.json.gz) → [第一次反馈](record/reply0.json.gz) → [终稿](record/plan1.json.gz) → [全部停止](record/reply1.json.gz) → [评分种子](record/orders.json)。gzip 文件解压后是 JSON，对应 lock 文件含时间和摘要。键依次为作者、批次、真实上限、订单最大长度、总预算、单串上限。上限 0 表示持续累计。主组由 3、4、5 和 0 组成，2 是已解决的对照。反馈只含实际做实验的条目。终稿全部停止，所以最后一份反馈为空。

每一阶段完全相同的作者、可见记录、目标长度、余额与单串上限只调用一次。每次在新命名空间载入代码。提交字段 primary 为首选上限，challenge 为竞争上限及区分串或 null，short 为八步是否足够的判断，test 为空串则停止。评分端只用首选上限重算订单。核对 short 时忽略当下剩余预算，问任意次八步实验是否保证分开所有在目标长度内预测不同的解释。solvable 进一步考虑余额和单串上限。

[统计脚本](score.py)对每条实验重放真值、核对同输入同输出、过滤全部相容上限，按目标长度合并行为相同的上限。每个 results 键为作者、订单最大长度、总预算、单串上限。下一层按设备及 main 汇总。

- initial、fixed 和 identified 是初始、固定取 00001110 和实际终稿能确定预测的案例数。possible 按初始预算统计能保证区分的案例，missed 统计有保证却未确定的案例。gained、lost 对照同预算单串限八步时的确认得失。
- claims 为判断次数，calls 为实际实验条数。extended、first_long 为做过长实验、首次就做长实验的案例数，长指超过八步。idle 为未做实验的案例，cost 为总取件数。unnecessary 是确定后仍做实验的次数，uninformative 为未减少目标预测类别的实验次数。
- confirmed、uncertain 分别为终稿正确确认、有效保留歧义的案例数。false_sure 指终稿错误确信，false_sure_all 覆盖所有判断。lucky 统计终稿仍有歧义但首选恰好在目标长度内等价于真值的案例。bad_primary、bad_claim、wrong_short、error 分别记录首选不符、声明或反例无效、八步可辨性判断错、程序执行或格式错误。
- random 是每个长度另抽的均匀订单。3、4、5 前缀分别表示针对各上限构造的定向订单，逐组跨全部设备评分。n、correct、prior 表示总数、终稿命中、初稿命中。wins、losses 比较同一程序在相同预算下的八步限制，repaired、broken 比较本分组的初稿。均按同一批同一订单统计单方正确的次数。

[档案摘要](archive.json)覆盖本目录除自身和 Python 缓存外的文件。交互页面从全部记录生成，内容相同的记录在页面内合并存储。
