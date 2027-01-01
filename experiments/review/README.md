# T33 · 盲评与拒绝退步版本

[研究报告](../../docs/35-review.zh-CN.md) · [交互审阅](../../docs/review.html) · [事前方案](protocol.md) · [汇总](summary.json)

## 复算

从仓库根目录执行。使用 Python 3.14.4 标准库、Linux x86-64 和 libseccomp。无需联网或模型。只运行可信任的本地程序。全量复核逐局另启原 RGB 工作进程，保持原两秒时限，最多 16 组并行。资源紧张时可先只复算统计。

```sh
python3 -ISB experiments/review/test_review.py -v
python3 -ISB experiments/review/score.py
python3 -ISB experiments/review/score.py --full
python3 -ISB experiments/review/reader.py --check
```

[计分脚本](score.py) 检查封存文件、调用顺序、开局去重、组内配对、评分和所有选择结果。加 --full 重跑 336 组，逐局核对胜负、分数、步数和轨迹摘要（含画面、动作和说明），忽略执行时间和宿主隔离标记差异。去掉 reader.py 的 --check 即从原记录重建 HTML。材料与评审理由均随仓库提供，重新抽取模型回答不在复算范围。

## 如何读记录

- [封存清单](lock.json) 包含三份首版、21 份候选、计划和[协调脚本](coordinate.py)的文件摘要。T32 的锁继续检查原裁判、通用生成器和 T31 评测接口。任务 1、2、3 依次为供水、峡谷、棱镜。版本编号第一位指任务，第二位 A 指首版，1 到 4 依次为 [T31](../method/records/) G0 第 1、2 轮与 G1 第 1、2 轮，5 为 [T32](../forecast/records/) B，6、7 为[机制对照](controls/)。与首版的具体差异见 coordinate.py 中 EDITS。
- [七组分配](mapping.json) 每行给出一对评审看到的三个版本。例如第 1 组评审为 1B、1C，读到的三个版本是 14、25、31。评审不知道这些编号。两人的输入按[评审说明](assignment.md)提供，可从 coordinate.inputs("1B") 重建初评材料。复评中只有 [coin.json](records/1/coin.json) 所列一人得到新增证据，调用 inputs 时传 extra=True。B 和 C 是组内编号，和 T32 的作者没有对应关系。
- [records/](records/) 中每个评审目录的 first.json 与 last.json 保存对三题的概率、理由和风险。[receipts/](receipts/) 为本地时间和文件摘要。没有外部时间认证。评审在同一主机上使用同一模型，靠独立上下文、指令与分目录隔离，无法独立核查所有开发期访问。
- [cases/](cases/) 按任务与阶段保存 seed 和 case_id。[results/](results/) 每个版本的每组 rows 与对应 pairs 逐行对齐，列名在 fields。test0 到 test9 用于预测和分类。stress 只评估选择的后果。summary 中 paired.net 为候选相对 A 新增胜局减退步局，score 是总分差，better 表示整批严格胜出，equal 表示胜局数和总分都相同。压力组和训练数据均不参与最终分类。
- summary 中 primary.panel 按 1 至 7 组给出两臂 Brier 变化差，subsets 分列全体、历史改写和机制对照。extra_first 与 extra_last 对应后来收到新证据者的初评与复评，control_first 与 control_last 对应只重新思考者。choices 中 extra 为只看追加 130 局合计的机械规则。false_accept 与 false_reject 给出具体编号，picked 给出模拟采用版本。未定版本不会计入这两类错误。

## 旧能力复核

[开始前](regression/before.log) 与[完成后](regression/after.log) 均在仓库根目录执行以下命令。测试计时可以变化。本轮没有安装或替换 Skill。

```sh
set -e
python3 -ISB tools/verify.py
python3 -ISB experiments/transfer/test_lab.py -v
python3 -ISB tools/verify_transfer.py --smoke
python3 -ISB experiments/blind/analyze.py
python3 -ISB experiments/blind/reader.py --check
python3 -ISB experiments/blind/offline.py --host
python3 -ISB experiments/method/analyze.py
python3 -ISB experiments/method/reader.py --check
python3 -ISB experiments/method/check_offline.py --host
python3 -ISB experiments/forecast/test_forecast.py -v
python3 -ISB experiments/forecast/analyze.py
python3 -ISB experiments/forecast/reader.py --check
```
