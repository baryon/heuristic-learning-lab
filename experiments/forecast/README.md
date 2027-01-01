# T32 · 判断一次改写能否重复胜出

[研究报告](../../docs/34-forecast.zh-CN.md) · [比较九位作者的判断](../../docs/forecast.html) · [事前方案](protocol.md) · [评分结果](summary.json)

## 复核

在仓库根目录执行。开发和验证使用 Python 3.14.4、标准库、Linux x86-64 和 libseccomp。无需模型或网络。只运行可信的本地程序。默认复算统计、重新构建给作者的训练样例并核对摘要。全量复核还要重跑全部程序，因使用 16 个并行进程和逐步两秒的原时限，建议在有足够资源的机器上运行。

```sh
python3 -ISB experiments/forecast/test_forecast.py -v
python3 -ISB experiments/forecast/analyze.py
python3 -ISB experiments/forecast/analyze.py --full
python3 -ISB experiments/forecast/reader.py --check
```

全量重跑比对配对开局、轨迹摘要、得分、胜负、步数以及留出集逐步动作，忽略宿主隔离标记差异和实际耗时。测试覆盖胜局优先、平局、开局错配、概率越界、重抽单位和未采用时的分母。静态页面可直接用浏览器打开。去掉 `reader.py` 的 --check 会从记录重建页面。

## 文件与字段

- [封存清单](lock.json) 固定 T31 提交、三道题的原始首版、裁判、原 RGB 接口、预算、[开发委托](assignment.md)和[接口说明](interface.md)。[主持脚本](host.py)只在生成实验时按阶段使用。复核已有归档不需要重新调用作者或再次抽样。
- [records/](records/) 中 1、2、3 依次表示供水、峡谷和棱镜。A 表示 T31 首版，目录内只有本轮训练摘要和九局可见轨迹。B、C、D 代表独立作者编号，各自拥有一次改写机会。没有给某个编号单独增加提示。提案、候选源码、补丁、自检、训练反馈和两次概率判断均按作者保存。
- [receipts/](receipts/) 的摘要和时间供核验顺序。封存是本机记录，没有外部时间认证。作者间依靠新上下文、分目录和指令隔离，无法从 Git 重建模型采样或审计全部开发期访问。
- [cases/](cases/) 按任务与批次记录配对的种子和实际 case_id。每题的 train、confirm、validation 为 100、30、100 局。test0 到 test9 和 stress 各 300 局。[results/](results/) 内的 rows 与对应的 pairs 按位置对齐，列名见 fields。trace 同时覆盖 RGB、动作和说明。最终批次的 actions 单独保留逐步动作，便于识别动作相同但解释不同的程序。
- [统计脚本](analyze.py)中 better 为整批严格胜出，equal 为整批胜局数和总分均相同。汇总内 net 为新增胜局减退步局数，score 是总分差。standard 合并同一作者的十批，不参与原先逐批预测的打分。stress 不计入作者概率校准。actions 统计两程序在至少一步采用不同动作的开局数，AB 表示首版与 B 比较。
- first 与 last 是两次主观预测。half、train_gate、train_sample、extra_sample 为事前固定的四个概率参照。choices 中 never 与 always 为始终保留和始终替换。g0 要求训练、确认、验证均严格胜出，extra_gate 把两批追加样本合在一起比较。自评采用门槛为严格大于 0.5，未采用时归入首版，计入分母。
- 本轮仅研究选择判断。未导出新包或替换已安装策略。旧包与已有研究的检查结果保存在 [开始前](regression/before.log)和[完成后](regression/after.log)。
