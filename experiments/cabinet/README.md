# T9 · 会自动重排的工具柜

[研究正文](../../docs/11-cabinet.zh-CN.md) · [逐步对照柜序](../../docs/cabinet.html) · [事前约定](protocol.md) · [统计结果](summary.json)

## 复算与重跑

在仓库根目录使用 Python 标准库。归档运行使用 Linux x86-64 和 CPython 3.14.4。

```sh
python3 -ISB experiments/cabinet/test_cabinet.py -v
python3 -ISB experiments/cabinet/develop.py audit
python3 -ISB experiments/cabinet/hypotheses.py
python3 -ISB experiments/cabinet/score.py
python3 -ISB experiments/cabinet/viewer.py --check
python3 -ISB experiments/cabinet/run.py rerun --jobs 8
```

前五项分别检查规则和计分边界、重建开发读数与试运行、重放两组竞争解释、核对档案及分差、重建交互回放。最后一项重新运行全部正式班次以及初始规则检查，按字节核对逐步记录。可按机器负载调整并发数。命令不会覆写记录。用浏览器打开本地 docs/cabinet.html 即可查看两套并排的工具柜。

## 开发过程

[开发说明](brief.md)与[历史数据](history.csv)为两位作者起始时全部可用的任务信息。[首次封存](record/lock.json)还包含未向作者提供的[真实规则](world.py)、[两份参照](reference.py)、[开发脚本](develop.py)、[运行器](run.py)与[隔离进程](channel.py)。脚本复用 T1 的执行限制。两位作者均可用标准库自造测试。说明中的自测数字由作者报告，以下复核面向共享实验记录。

| 阶段 | B | C |
|---|---|---|
| 提交假设与实验 | [计划](record/B-plan1.json) · [回答](record/B-answer1.csv) | [计划](record/C-plan1.json) · [回答](record/C-answer1.csv) |
| 写首版与试运行 | [说明](record/B-review1.md) · [B1](programs/B1.py) · [日志](record/B-pilot.csv) | [说明](record/C-review1.md) · [C1](programs/C1.py) · [日志](record/C-pilot.csv) |
| 判断失效与再实验 | [计划](record/B-plan2.json) · [回答](record/B-answer2.csv) | [计划](record/C-plan2.json) · [回答](record/C-answer2.csv) |
| 修订版 | [说明](record/B-review2.md) · [B2](programs/B2.py) | [说明](record/C-review2.md) · [C2](programs/C2.py) |

[第一阶段](record/stage1.json)、[第二阶段](record/stage2.json)、[第三阶段](record/stage3.json)、[第四阶段](record/stage4.json)保存当时文件的摘要和时间。[试运行样本](record/pilot.json)在首版交齐后抽取，[测试样本](record/test.json)在修订交齐后另抽。开发环境共享主机，由任务指令分隔材料。时间及摘要均为本地记录，未外部预注册。事后按两份计划另写了[假设复核脚本](hypotheses.py)，验证两套初始预测和复核时列举的竞争轨迹。它核对所给案例的读数一致性，不核定作者自设的全部候选空间。初始实验的 line 为 0。复核实验的 line 对应试运行设备，仅保留该设备结束时的放回设置，柜序重置为 01234。

## 读表

- [原始记录](record/)里，Fixed 始终按初始规则更新。Bank 事前知道三种规则，联合追踪规则与柜序，每步假设保持当前规则的概率为 98%，切到其他两种各 1%。两者都不做实验。initial 文件记录四份提交在 3,125 条长度为五的序列上不查且无回传时的预测。
- 正式记录的 i 从 0 开始，每两个相邻班次为一组，起点为偶数。每个情境 256 班，每班 72 步。guesses、asks、offers 分别是备选位置、实验请求和建议工具。actual 中的短横代表普通取件，数字表示真正执行实验的工具。alarms 逐步记录报警。所有这些字段均按字符串保留前导零。status 记录执行状态。
- [计分脚本](score.py)从初始柜序开始，根据实际取件一步步重算。每次实验用掉一步，观察实验工具原位置。普通猜测即使没有读数回传也计分。每种排期分别更新柜序。重放验证条件分叉前的共有历史，互换时用两班中较早的分叉时刻。程序每班重新创建实例，提交给进程的输入只含可见信息。
- summary.json 的 scores 按程序、排期和情境列出总分与总查询数，除以 256 得每班均值。alerts 的 detected 与 late 合计为发生变化后报警的班次，late 指短暂变化恢复后才报警。delay 按首次报警步减切换步取中位数。effects 中 revision 按修订自主减首版自主，其他四项按修订自主减对应排期。每个情境的 net 和 after 均为总分差，后者从第一次切换的下一步起算。主指标与四项辅助指标的情境权重不同，见[方案](protocol.md)。
- [档案摘要](archive.json)覆盖本目录下除摘要本身及 Python 缓存以外的文件。正式实验的复现只使用已交付程序，不会重新生成作者的代码。
