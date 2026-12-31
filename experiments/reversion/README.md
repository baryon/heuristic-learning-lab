# T6 · 故障消失后如何回退

[研究报告](../../docs/08-reversion.zh-CN.md) · [收支平衡点与回放](../../docs/reversion.html) · [事前约定](protocol.md) · [汇总](summary.json)

## 运行

使用仓库根目录、Python 标准库，采集环境为 Linux x86-64、CPython 3.14.4。评分命令根据保存的原程序轨迹和种子重建所有分支，检查配对、成本、统计量和轨迹摘要。最后一条命令还会把 T5 两份原程序放入独立解释器，从头运行并与记录逐行比对。按主机容量调整并行度。

```sh
python3 -ISB experiments/reversion/test_reversion.py -v
python3 -ISB experiments/reversion/score.py
python3 -ISB experiments/reversion/viewer.py --check
python3 -ISB experiments/reversion/run.py --jobs 8
```

打开离线网页可重算不同恢复比例下的期望得分，选择 0 至 511 号配对查看工件命中、错分与停产。图上各行的「免查」只指接管后不追加复查。每条线在接管前仍可执行原程序选择的台架实验。

## 对照与重建

- [锁定记录](record/lock.json)覆盖方案、[接管逻辑](controller.py)、T5 的输入生成器、两份程序、原始种子及工作进程。之后抽取 [512 个新种子](record/seeds.json)，与 T5 排重。均为本地时间戳与摘要，没有外部预注册。
- [原始观测](record/)按起始程序 B/C、反馈档 sparse/full 及结局 return/known 分为八张 CSV 表。return 恢复，known 持续。index 对应种子序号。保留 moves 字符串前导零。requests、probes、alarms 分别是查询建议、实际台架输入与结果、报警时刻。均从第 1 步计，格式与 [T5](../timing/README.md)一致。
- 每条流只执行一次原程序。首个无误记且能区分 F 和 K、支持 K 的查询是确认点。选择动作不影响下一件工件，因此可以在此处复制实际历史，下一步起执行不同控制器，对每个分支分别决定要不要查、应观察哪些反馈。没有复用原程序在接管后的决策或查询结果。未确认的流沿用原始动作。全程每条线仍最多查四次。接管程序只收到当步工件、时间、剩余额度和已执行动作的可见结果。
- original 为 T5 原版，lock 确认后一直用 K，one、two 对应一次、两次普通反证，带 _check 的版本还允许一次台架复查。比较键按新版本减参照版本排列。dropped 表示在追加实验当步，未复查的对照实际能得几分。gain、loss 为其余步的胜负翻转。
- before_split 统计两种结局分叉前已经确认的流，any_revert 为至少一次回退，wrong_first_revert 为首次回退时实际仍有故障，reapply 为回退后至少重启一次 K。incorrect_standard 统计接管后与无噪声标准出口不同的生产决策，排除查询步。median_wait 仅计恢复后已经在用 F 或最终恢复到 F 的接管记录，分叉时已经回退记 0，之后从恢复当步计到首次回退的观测步。未回退者不计入中位数，须同时看 reached_F_after_recovery。原始程序没有显式接管状态，故其回退相关字段不作解释。
- [归档清单](archive.json)包含本实验目录内除清单本身和缓存外的文件。外部 T5 依赖另由 lock.json 检查。网页位于目录外，由 viewer.py 单独验证。
