# T17 · 独立出题与运行时规则归纳

[正文](../../docs/19-synthesis.zh-CN.md) · [逐批看预测](../../docs/synthesis.html) · [事前约定](protocol.md) · [统计](summary.json)

## 复核

从仓库根目录运行。参考环境为 Linux x86-64 和 CPython 3.14.4，只用标准库。提交代码在本地运行，未提供安全沙箱。首次加载会读取 T13 至 T15 已归档的模型，不能只复制本目录。所有复核命令均保留档案。

```sh
python3 -ISB experiments/synthesis/test_synthesis.py -v
python3 -ISB experiments/synthesis/score.py
python3 -ISB experiments/synthesis/viewer.py --check
python3 -ISB experiments/synthesis/replay.py B N1 0 32414020
python3 -ISB experiments/synthesis/trial.py rerun --jobs 8
python3 -ISB experiments/synthesis/reference.py --jobs 8
```

replay.py 接受作者、机制、批次（0 至 5）和任意一条长度 1 至 12 的取件串。它直接运行三个阶段封存的模型，并另列真实位置。trial.py 重跑程序、逐轮核对模型与预测。reference.py 重做排除检查与旧库对照。完整重跑可按机器调节并发数。每次 infer 的时间限制为 12 秒，在速度不同的机器上可能产生超时差异。

## 谁在什么时候看到了什么？

1. [初始锁定](record/lock0.json)包含[求解题面](brief.md)、[出题约定](setter.md)、[旧库](legacy.py)、本轮方案和跨轮依赖。两个同模型的新上下文各获得题面和旧库及其依赖。工作目录分开，依靠任务约束隔离。没有发放任何正式测试数据或对方的方案。
2. [两份提交](record/lock1.json)锁定后才独立出题。另一个全新上下文只收到出题约定与旧库及依赖。出题者的[规则](record/setter/setting.py)、[说明](record/setter/design.md)和[运行器](trial.py)一同[锁定](record/lock2.json)，然后才抽取[作业种子](record/seeds.json)。[出题反例](record/witnesses.json)只用于核对机制超出旧范围，求解程序没有收到这些反例。所有时间与文件摘要为本地记录，未作外部预注册。
3. 两份代码都只接收本台观测。每个阶段先独立加载推理程序，取得模型和实验，再将模型按紧凑 JSON 往返，在新载入的预测器中分别预测所有已知序列及实验。对每条取件串检查所有前缀。所有设备的同一阶段预测落盘并记录摘要后才产生反馈。第三阶段保留接口的实验字段，不执行。
4. [测试种子](record/test.json)在首次终稿封存后生成，纠正评测器时沿用原种子。按机制分别抽取 192 笔十二步订单。每个机制内所有批次、作者、阶段共用订单。两位作者的同批次还共用初始作业。批次只改变训练作业，不能把同一真实机制的各笔订单视为独立的开发重复。

| 作者 | 推理和预测代码 | 开发者说明 |
|---|---|---|
| B | [engine.py](record/B/engine.py) | [假设范围](record/B/note.md) |
| C | [engine.py](record/C/engine.py) | [假设范围](record/C/note.md) |

## 评测器修正记录

首跑中我把生成器定义的参数顺序写反了。原定的 24 条八步作业变成 8 条二十四步，192 条十二步评分订单变成 12 条一百九十二步。超出题面支持长度的输入导致 54 次预测异常。该次结果全部作废。[失效记录](record/invalid.json.gz)以压缩 JSON 保存原运行器、锁定清单、旧种子和原始各阶段输出，每个键为原相对路径，值为原文件文本。可使用标准库 gzip 和 json 检查。

将生成器参数改为长度在前、条数在后，增加形状断言，重新记录运行器摘要。两个阶段的种子都使用原值，重跑时按正确长度重新分段，随机数字流完全相同。原先已锁定的作者程序、题目和出题方说明均未修改。修正后的时间是重新执行时间。修正时研究者已知种子，不声称这是另一次全新盲测。单元测试比较失效记录与新记录的种子、两组输入形状和出题文件摘要。

## 记录口径

- [第一阶段](record/phase0.json) → [读数](record/answers0.json) → [第二阶段](record/phase1.json) → [读数](record/answers1.json) → [终稿](record/phase2.json)。每个键为批次、机制、作者，批次从零计。proof 是本台记录索引，null 表示没有报告旧库失效。primary 和 rival 是可执行假设的序列化参数。x、y 是两份假设的预测列表，最后一项是下一条自选实验的预测。commit 和 receipt 文件保留各阶段的时间与摘要。
- [测试预测](record/predictions.json)按阶段、批次、机制、作者索引。每项按订单顺序拼接 192 条位置字符串。所有前导零都需保留。[旧库复核](record/reference.json)中的 remaining 是本台记录下的旧候选数，valid_proof 检查提交的证据是否足以排除旧库。[复核器](reference.py)不会要求作者给出最短证明。
- [统计脚本](score.py)的 new、old 两组分别汇总四种独立变化和十四种旧机制。rounds 依次为初稿、一次反馈后和终稿。correct 为整笔命中数，rate 为百分比。proof 是有效排除的批次数，invalid 是错误报告次数。fits、fits_rival 是能准确复现所有已见记录的批次数。distinct 要求两种解释同时符合历史且对实验预测不同。only_main、only_rival、neither 仅在这个子集计数，main_hit、rival_hit 统计所有自选实验上的命中。perfect 要求整批新订单全部猜对，success 还要求有效证明与完整回放。wins、ties、losses 为终稿相对初稿的逐批比较。
- oracle 逐一比较 15,558 个条目在整套评分订单上的整笔命中数，各机制取最佳值，乘以六个作业批次汇总。fitted 仅在终稿统计，在本台最终的作业和实验上按逐位命中最多取一个旧候选，再用它预测评分订单。两种对照的平局取首个。分支只有在剩余位置全部命中也不能胜过当前最好时才提前终止。旧库条目有重复行为，没有把条目数当作独立假设数。
- [档案摘要](archive.json)覆盖本目录除自身和 Python 缓存外的文件。
