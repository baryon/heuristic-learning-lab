# T18 · 从失败记录修订推理程序

[研究报告](../../docs/20-revision.zh-CN.md) · [交互对照](../../docs/revision.html) · [事前约定](protocol.md) · [逐台统计](summary.json)

## 复核

在仓库根目录运行，使用 Linux x86-64 与 CPython 3.14.4 标准库。保留 T13 至 T17 的依赖。提交程序会直接运行，环境没有安全沙箱。

```sh
python3 -ISB experiments/revision/test_revision.py -v
python3 -ISB experiments/revision/score.py
python3 -ISB experiments/revision/distinguish.py
python3 -ISB experiments/revision/viewer.py --check
python3 -ISB experiments/revision/runner.py rerun --jobs 8
```

score.py 从原始记录核对封存顺序、观测、开发者的预测与逐笔得失。输出按初稿、收到一次反馈后、终稿的顺序，每组为原版命中、新版命中、改对、改错。distinguish.py 是事后分析，穷举七步历史并一次比较最后五个可能取件，另核对封顶模型在开发记录、程序实验与评分订单上是否能与累计模型区分。viewer.py 核对生成的离线页面。runner.py 重新执行整套推理、验证反证、读数与评分预测，并和所有封存输出比较。可调并发数。每次推理上限为 12 秒，慢机器可能超时。复核无需抽取新种子。

## 档案顺序

1. [锁定输入](record/lock0.json)。[stages.py](stages.py) 从 T17 取每位作者第 0 批的 26 行观测和第一笔预测错误的订单。给出其原版、[原题面](../synthesis/brief.md)、旧库及依赖、本轮[题面](brief.md)和本人的失败记录。沿用原有两个独立开发上下文，工作目录分开，使用指令隔离。未公开设备设置和研究者增加的[三种变化](variants.py)。
2. [锁定开发者假设](record/lock1.json)。分别运行两份预测函数，从代码获取历史命中数和实验预测，再发放[实测](record/receipt.json)。两位作者分别有两次开发实验。下表保留每一步的输入和输出。
3. [锁定修订和运行器](record/lock2.json)，再抽[作业与测试种子](record/seeds.json)。训练作业在同批次跨设备、版本和作者共用。评分订单在同一机制内跨批次、版本、阶段和作者共用。每种机制各 192 笔，批次从 0 开始。所有时间和文件摘要都来自本机。
4. 程序每批另有两次自选实验。每个阶段在所有程序提交后记录摘要与时间，随后才产生对应读数。开发实验的选择和结果均未输入程序。重用 [T17 的加载、执行与序列化检查](../synthesis/trial.py)。runner.py 对每份声称足以排除旧库的证据重新枚举旧库。

| 作者 | 原版 | 失败 | 假设与说明 | 计划与预测 | 实测 | 修订与说明 |
|---|---|---|---|---|---|---|
| B | [原程序](../synthesis/record/B/engine.py) | [输入](record/B/failure.json) | [代码](record/B/hypotheses.py) · [解释](record/B/stage1.md) | [实验](record/B/plan.json) · [预测](record/B/claims.json) | [读数](record/B/response.json) | [新版](record/B/revised.py) · [复核](record/B/review.md) |
| C | [原程序](../synthesis/record/C/engine.py) | [输入](record/C/failure.json) | [代码](record/C/hypotheses.py) · [解释](record/C/stage1.md) | [实验](record/C/plan.json) · [预测](record/C/claims.json) | [读数](record/C/response.json) | [新版](record/C/revised.py) · [复核](record/C/review.md) |

## 数据格式

[初稿](record/phase0.json.gz) → [读数](record/answers0.json.gz) → [一次反馈后](record/phase1.json.gz) → [读数](record/answers1.json.gz) → [终稿](record/phase2.json.gz) → [测试预测](record/predictions.json.gz)。用标准库 gzip 解压为 JSON，同名 lock 文件为时间和摘要。键按批次、机制、版本排列，B0、B1、C0、C1 的数字 0 表示原版，1 表示新版。测试预测另在开头加阶段号，值依次拼接 192 条十二步读数。机制 N1 至 N4 沿用 [T17 设置](../synthesis/record/setter/setting.py)，其余旧机制见 [T15](../unlabeled/world.py)。

阶段记录中 proof 为反证行号，valid_proof 为验证结果。primary 和 rival 是两种模型，x 和 y 是相应的已知记录回放及下一条实验的预报，终稿不再执行实验。summary.json 的 development 为开发者对照，scores 为各组各阶段的原版和新版逐笔比较。controls 包含 T17 除 N2 外的 17 种机制，extra 仅汇总三种追加变化。n、old、new 分别为整单预测总数、原版命中、新版命中。wins、losses 分别为新版单独正确、原版单独正确的订单数。changed 包含两版都错且预测不同的情况。fit、proof、invalid、error 依次为全部回放正确、有效反证、无效反证、执行或输出错误的批次数。无效预测计零分。

[档案摘要](archive.json)覆盖本目录中除自身和 Python 缓存外的文件。
