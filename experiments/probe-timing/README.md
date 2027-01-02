# T44　纸镇夜灯验证时机

[研究报告](../../docs/46-probe-timing.zh-CN.md) · [时机回放](../../docs/probe-timing.html) · [事前协议](protocol.md) · [选型理由](decision.md) · [离线实验技能](../../.agents/skills/play-paper-timing/)

## 运行 S

从仓库根目录执行。T43 的 [T](../../.agents/skills/play-paper-probe/) 仍是控制基线。T44 交付的 S 在连续两个新位置的读数都未改变提案后，才主动改测一个分歧格。自然验证和撤销机制在等待中照常运行。每台最多改变一次测量请求。

```sh
python3 -ISB .agents/skills/play-paper-timing/scripts/check.py
python3 -ISB .agents/skills/play-paper-timing/scripts/run.py --task experiments/probe-timing/task --episodes 10 --seed 1255790956121936019
python3 -ISB .agents/skills/play-paper-timing/scripts/run.py --task experiments/probe-timing/task --episodes 10 --stress --seed 842223725000649424
```

仅需携带技能目录和 [task](task/) 下两个文件。请使用可信的本地程序和裁判。每次生成 runs 下的新目录，包含 episodes.json 和 replay.html。裁判与 T43 逐字节相同，技能名称及任务元数据独立。程序只用纯代码，包大小 25,140 字节，学习参数为零。[等待概率](hazards.json)仅供研究主持器执行 W 对照，不进入 S 的包。

标准档按种子轮换 N、E1、E2、B、K，压力档为 X。按第 28 次的终局控制至少六行最优计胜。研究主比较另以隐藏起点起的连续 16 次为准。[标准](offline/standard/)和[压力](offline/stress/)两档各 10 胜。验收在空环境临时目录检查文件访问、网络限制、进程和导出前后的逐帧行为。[发现记录](offline/scan.json)只表示仓库能列出该技能。20 张验收表互不相同，与 T41 至 T44 正式设备及前三轮验收设备无重合。其中 5 张出现在 T39 的训练或盲测中，11 张出现于 T40 正式样本。它们只用于验收，未纳入研究分数。

## 重放研究

```sh
python3 -ISB experiments/probe-timing/test44.py -v
python3 -ISB experiments/probe-timing/verify.py
python3 -ISB experiments/probe-timing/verify.py --full
```

使用 Linux x86_64、Python 3.14.4 和标准库。受限运行需 libseccomp.so.2，隔离验收还需 /usr/bin/strace、/usr/bin/python3 和 Landlock。常规复核检查阶段顺序、摘要、历史校准、设备去重、抽签、全部可能时刻、动作与证据前缀，重建逐台分数、随机期望、配对区间、交换检查、离线包和回放。完整模式另外重新执行所有工作进程并重做两档隔离验收。运行时间仅记录，不参与确定性比对。

正式 400 台 × 6 情形 × 5 程序共 12,000 局，另有 4,395 条不同时间的改测路径，每局 29 次决策，零执行错误。F 在 2,400 个设备情形组合上直接计分。工作进程地址空间上限 256 MiB，单帧限 2 秒。正式程序各组的第 95 百分位耗时最高为 533 微秒，单步最大为 6,525 微秒，含通信，不含冷启动。

[首次重放](interrupted.log)在基线阶段收到终止信号，退出码 143，日志没有报告程序异常，原因未确定。换用 b3c2726 的另一份干净索引副本从头运行，[完整日志](full.log)包含五项测试、T44 全量重放、直接运行压力档、T39 至 T43 常规复核及 T5 五项检查。最初的归档目录与 T5 重名，旧协议已恢复。见[恢复经过及核对方式](relocation.md)。

## 证据与索引

| 提交 | 内容 |
| --- | --- |
| d9e6598 | [协议](protocol.md)、[选择依据](decision.md)、[历史文件摘要](baseline.sha256) |
| 50eeb66 | [校准与抽样](plan44.py)、[稳定规则](stable.py)、[完整 S 程序](S.py)、[随机等待概率](hazards.json)、[运行与分支](trials44.py)、[计分](score44.py)、[旧设备自测](test44.py) |
| b5f7413 | [新设备](devices.json)、[抽签序列](coins.json)、[离线种子](offline-cases.json) |
| bb6c514 与 dff9e69 | [五组逐步输出](results/) |
| f5afe24 | [全部改测时刻的重放](alternatives/)、[原封存记录](original-seals/)和[迁移后摘要](seals/) |
| c83542d | [逐台分数与时间权重](scores.json)、[汇总](summary.json) |
| e43e3b7 | [离线生成和隔离验收](release44.py)、[离线证据](offline/) |
| 5822f9a | [独立复算](audit44.py)和[失分分解](audit.json) |
| b3c2726 | [回放生成](viewer44.py)、[页面](viewer.html)、[浏览器核对](check-viewer.js)、[复验入口](verify.py) |
| d2571c5 | [完整复验日志](full.log)和[中断记录](interrupted.log) |

将[交互回放](../../docs/probe-timing.html)下载到本地，用支持 DecompressionStream 的浏览器打开。点击上方时机可替换右侧路径。左侧可选 T、W、V 或 I。右上角切换采用表和后台提案。浏览器检查覆盖 8,236 个画面和所有替换时刻，另核对五个案例及 390 像素窄屏。

以新形状 021 号灯为例，数组下标为 20。第 0 帧显示旧表，`actions[t]` 包含已读第 t 次测量后的决定，实际请求的下一格及读数看 `obs[t]`。S 和 T 自己选点。W 和所有替换路径的 `actions` 保留 V 的原始请求，主持器仅按 `forced` 替换一次，随后按实际观测运行。

```python
from pathlib import Path
import gzip
import json

p = Path("experiments/probe-timing")
x = json.loads((p / "scores.json").read_text())["X"]
print(x["timing"][20])
with gzip.open(p / "results/X/S.json.gz", "rt", encoding="utf-8") as f:
    record = json.load(f)[20]
print(record["actions"][17], record["obs"][17])
```

`timing` 的 T、S、W 为自首次机会起已等待的步数，null 代表没有改测。每个 options 元素记录决策步 t、替换位置 k、原位置 default、稳定计数、得分和 W 选中该时刻的无条件概率 p。第 t+1 步才会读到改测结果。最后一项为全程不改测。压缩分支记录每 50 台一份，每条为设备下标、决策步 t 和完整轨迹。
