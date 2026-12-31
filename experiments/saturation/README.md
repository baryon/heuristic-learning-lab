# T19 · 在配对设备上检验运行时实验

[正文](../../docs/21-saturation.zh-CN.md) · [离线实验台](../../docs/saturation.html) · [事前约定](protocol.md) · [统计结果](summary.json)

## 复核

在仓库根目录用 Linux 与 CPython 3.14.4 的标准库运行。需要保留 T13 至 T18 的归档，求解程序在本机执行，无安全沙箱。rerun 核对已有记录，不抽新种子。可按机器调整并发数，每次推理限 12 秒。

```sh
python3 -ISB experiments/saturation/test_saturation.py -v
python3 -ISB experiments/saturation/score.py
python3 -ISB experiments/saturation/frequency.py
python3 -ISB experiments/saturation/verify_counts.py
python3 -ISB experiments/saturation/viewer.py --check
python3 -ISB experiments/saturation/run_trial.py rerun --jobs 8
```

[运行器](run_trial.py)从 T18 原样加载 [B](../revision/record/B/revised.py) 和 [C](../revision/record/C/revised.py)。执行前检查上轮文件摘要、[本轮封存](record/lock.json)和[训练种子](record/seeds.json)。按 Random.choices 均匀抽取作业，若一批中有任何一行分开累计和封顶 3，整批舍弃，再取下一批。随机实验用独立种子，每批依次取两条。固定实验用 B 的[开发方案](../revision/record/B/plan.json)。每台在三组实验下逐次运行，同阶段作者和输入完全相同的调用复用结果。每次按程序推荐或指定取件，给回实际执行的取件串和实测位置。程序预测时看不到组别、机制与其他设备。只有 self 组原始建议中的实验预报直接对应实际执行的实验。

## 从记录到统计

[初稿](record/phase0.json.gz) → [首次读数](record/answers0.json.gz) → [更新](record/phase1.json.gz) → [第二次读数](record/answers1.json.gz) → [终稿](record/phase2.json.gz) → [评分种子](record/orders.json) → [预测](record/predictions.json.gz)。gzip 文件解压后是 JSON，对应 lock 文件记录摘要和本地时间。全部封存为本机记录。各阶段先记录程序的主、竞争模型，已知行回放和建议实验的预报，再发放两次读数。字段说明沿用 [T18](../revision/README.md)。

键按作者、批次、设备、实验方案排列。批次从 0 开始。full 表示累计，3 表示封顶 3。4、5 的可见记录逐条与 full 对照，直接使用同一预测，分别按各自真值打分。self、random、fixed 依次指程序自选、随机、固定。测试预测的键在开头加阶段号。每份预测按每笔十二位相连，先是 512 笔均匀订单，再按上限 3、4、5 分别追加 20 笔定向订单。相同程序和相同序列化主模型只运行一次预测。

[统计脚本](score.py)重建全部观测、封存顺序与逐笔得失。[汇总](summary.json)中的 uniform 依次表示不实验、一次后和两次后的均匀整单命中数。vs_initial 和 vs_random 比较终稿与初稿或两次随机实验后的终稿。wins 仅当前方案正确，losses 仅对照正确，net 为两者之差。stress 按上限列出定向命中数。first、second、never 分别统计第一、第二次首次产生不同读数或始终未分开的批数。比较对象为该封顶机制与累计，full 组以封顶 3 为对手。perfect 要求均匀和三组定向订单全部正确。immediate 为首次分开后立即达到这一标准的批数。

[频数计算](frequency.py)和[另一种枚举](verify_counts.py)均为事后分析。前者按最近使用顺序记录各工具累计次数，相同状态下复用剩余序列数。后者模拟两排柜序，只枚举按首次出现顺序命名的工具串，遇到新工具时乘以未使用的工具数。未用工具在两台柜中同序且排在用过的工具之后，工具重命名不会改变两份读数是否相同。[交互页](../../docs/saturation.html)中的首选解释由全部评分预测与各机制逐笔匹配标注。手工输入取件串只运行页面模拟器，不会更改封存输出。

[文件摘要](archive.json)覆盖本目录除自身和 Python 缓存外的文件。
