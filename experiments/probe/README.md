# T43　纸镇夜灯定向验证

[研究报告](../../docs/45-probe.zh-CN.md) · [配对回放与换点地图](../../docs/probe.html) · [事前协议](protocol.md) · [选型](decision.md) · [离线 Skill](../../.agents/skills/play-paper-probe/)

## 运行 T

从项目根目录执行。T 由原有 V 的源码和[一次改测规则](redirect.py)拼成。它在完成报警点回查、原定诊断格无法区分新旧表、候选与现用表不同且有未用分歧格时，第一次就改测预测相差最大的位置。验证条件与 T42 完全一致。定向版独立安装，原来的两个技能保留。

```sh
python3 -ISB .agents/skills/play-paper-probe/scripts/check.py
python3 -ISB .agents/skills/play-paper-probe/scripts/run.py --task experiments/probe/task --episodes 10 --seed 3613853066637892214
python3 -ISB .agents/skills/play-paper-probe/scripts/run.py --task experiments/probe/task --episodes 10 --stress --seed 1134373133306546752
```

单独迁移时携带技能目录及 [task](task/) 中的两个文件。裁判与 T42 逐字节一致，任务标题和标识另设以便并存。只运行可信的本地裁判和程序。标准档按种子在 N、E1、E2、B、K 中轮换，压力档使用 X。每局 28 次测量，终局七行至少六行控制最优为胜。每次批跑在 runs 下建立新目录，包含 episodes.json 和 replay.html。研究另从隐藏起点起计 16 步累计得分，不能用终局胜局数替代。

交付包 24,684 字节，纯代码，学习参数为零。[标准档](offline/standard/) 10 胜，[压力档](offline/stress/) 6 胜 4 负，保存全部失败局。空环境隔离验收检查文件访问、网络限制、进程和导出前后的动作、理由及得分。[发现记录](offline/scan.json)确认仓库能列出该技能。20 张验收原表互异，与 T41 至 T43 的正式样本和 T41、T42 验收表不重合。其中 3 张曾在 T39 样本中出现，8 张曾在 T40 样本中出现。验收只用于检查包的行为。这 20 局均未计入研究统计。

## 复验

```sh
python3 -ISB experiments/probe/test43.py -v
python3 -ISB experiments/probe/verify.py
python3 -ISB experiments/probe/bounds43.py
python3 -ISB experiments/probe/verify.py --full
```

实验环境为 Linux x86_64、Python 3.14.4 与标准库，受限执行使用 libseccomp.so.2，隔离验收还需 /usr/bin/strace、/usr/bin/python3 和 Landlock。常规复核校验文件、封存先后、设备重建和去重、观测前缀、采用事件、控制动作、计分、统计、导出与回放。完整模式从头执行四组 9,600 局和 11,983 条替换路径，外加两批临时目录验收。逐步核对除原始耗时外的确定性输出。静态 F 直接算分，共 2,400 个参照。另行运行 bounds43.py 复算同一时刻最多能恢复的整表数和两项配对区间。

[完整日志](full.log)记录从 53f313a 的干净索引副本运行五项自测、完整重放、直接运行压力档及 T39 至 T42 常规复核。附录使用 2b7465f 新增的独立上限脚本。正式执行与替换分支均无运行错误。四组各情形的单帧耗时第 95 百分位最高 592 微秒，最大 4,839 微秒，含进程通信，不含冷启动。正式实验对每个工作进程限制 256 MiB 地址空间，每步限 2 秒。

## 证据索引

| 提交 | 内容 |
| --- | --- |
| 9a113f9 | [协议](protocol.md)、[决策依据](decision.md)、[基线摘要](baseline.sha256) |
| 042f58e | [生成与抽样](plan43.py)、[T](T.py)、[任务](task/)、[试验与穷举](trials43.py)、[计分](score43.py)、[旧样本自测](test43.py) |
| 2d171d2 | [400 台配对设备](devices.json)与[离线起始种子](offline-cases.json) |
| 886981c | [I 和 V 的原始轨迹](results/) |
| 874e068 | [T 和 R 的实际改测轨迹](results/) |
| d1e9231 | [全部替换路径](alternatives/)、[逐台分数](scores.json)、[汇总](summary.json) |
| c55ea80 | [打包与验收](release43.py)、[离线证据](offline/) |
| 8bf82a6 | [独立审计](audit43.py)、[换点前提案分解](audit.json) |
| 53f313a | [回放生成](viewer43.py)、[页面模板](viewer.html)、[浏览器核对代码](check-viewer.js)、[复验入口](verify.py) |
| 2b7465f | [事后上限复算](bounds43.py)和[结果](bounds.json) |
| 08d2dc9 | [完整日志](full.log) |

封存阶段见 [seals](seals/)。研究回放使用浏览器内置 DecompressionStream，下载后可离线打开。右上角切换采用表与后台提案，下方换点地图显示 X 中及时干预的设备在各合法位置上的累计分差。上方以 F 为参照，地图以 V 为参照。浏览器检查覆盖 6,264 个渲染画面、11,983 条替换成绩和四个示例，桌面和 390 像素窄屏均能显示。

## 从回放定位原始记录

以 X 的 041 号为例。设备号从 1 数，设备数组与单格编号从 0 数。第 0 帧显示旧表。动作 t 根据第 t 次读数提交，并要求第 t+1 次测量。`opportunities[40].t` 为 22，改测的是第 23 次。R 与穷举组保存 V 原始动作，请用 forced 和 obs 还原主持器实际请求的格。T 的选点由技能自身输出，改测当步的理由中保留了原定编号。

```python
from pathlib import Path
import gzip
import json

p = Path("experiments/probe")
x = json.loads((p / "scores.json").read_text())["X"]
print(x["opportunities"][40])
with gzip.open(p / "results/X/T.json.gz", "rt", encoding="utf-8") as f:
    r = json.load(f)[40]
print(r["actions"][22], r["obs"][22])
print(x["forks"][40]["alternatives"])
```

每条替换摘要存位置、16 步累计分、第 16 次采用表是否正确、同一步后台提案是否正确以及运行错误。`alternatives/026.json.gz` 保存第 026 至 050 号设备的完整替换记录，每条为设备下标、替换格、执行数据。压缩包每 25 台一份。无机会或计分窗外才换点时不重跑无关分支，随机期望计入 V 的原分。
