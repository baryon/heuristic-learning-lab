# T37 · 双馆巡签复核

[研究报告](../../docs/39-crossover.zh-CN.md) · [同步回放](../../docs/twin-halls.html) · [协议](protocol.md) · [自主选型成品 B](../../.agents/skills/play-twin-halls/) · [固定纯代码成品 C](control/play-twin-halls/)

## 启动和复验

所有命令从仓库根目录执行。启动需要 Python 3.10 以上和单独提供的可信[题包](task/)，策略无权重、无第三方 Python 包。完整复验实测于 Linux x86-64、Python 3.14.4，需 C++17 编译器 `c++`、`libseccomp.so.2`、Landlock ABI ≥3 和 `/usr/bin/strace`。禁网验收需要允许本地进程跟踪。

```sh
python3 -ISB .agents/skills/play-twin-halls/scripts/check.py
python3 -ISB .agents/skills/play-twin-halls/scripts/run.py --task experiments/crossover/task --episodes 10 --stress --seed 6319857062607532158
```

这批已公开的压力验收开局应为 9/10。输出目录中有 `episodes.json` 与 `replay.html`。把命令中的 `.agents/skills` 换成 `experiments/crossover/control` 可单独运行 C。两个同名包请分别安装。

```sh
python3 -ISB experiments/crossover/verify.py
python3 -ISB experiments/crossover/verify.py --full
```

第一条核对封存文件、抽样分区、晋级、选版、回退和逐局汇总。第二条还会重放全部 3,040 局，核对动作、结果和轨迹，重新编译独立穷举器验证 860 条最优路线，重新导出两个包，在临时目录复跑四批禁网验收，运行测试并核对回放、调用记录和性能汇总。成功时末行应为 `T37 full replay passed`。耗时和内存使用原测量值，不要求再次运行时逐微秒一致。

另可执行以下两项，分别检查本机的 Codex 发现能力和既有研究的回归。前者需另装 Codex CLI，本次使用 0.180.0。完整复验只比对归档的显式与自然语言调用结果，不发起新的模型会话。

```sh
python3 -ISB experiments/crossover/deploy.py --scan
bash experiments/crossover/regression/check.sh
```

## 哪些文件回答哪些问题

| 问题 | 查看 |
| --- | --- |
| 什么时候提出任务、冻结规则和分组？ | [委托](author-brief.md)、[作者校准](task/author.md)、[开发说明](developer.md)、[随机分组](assignment.json)、[时间和文件摘要](receipts/) |
| 两组为什么都选搜索？ | [B 的选择](records/B/decision.md)、[C 的选择](records/C/decision.md)，同目录下每版有计划、源码、成本声明及最终复盘 |
| 每轮改了什么，是否晋级？ | [逐轮差异](patches/)、[判定](decisions/)、[候选表](shortlist.json)、[抽盲测前的选择](freeze.json)、[交付决定](delivery.json) |
| 如何查原始成绩？ | [开局](cases/)与[逐局结果](results/)按批次和行号配对。[汇总](summary.json)中的 outcome 数组依次为胜局数与总分，comparisons 的方向是 right 减 left |
| 一局最多能拿几分？ | [可达点数和一条最优路径](maxima.json)，按原始记录顺序与成绩对齐。得分为 `maximum * 100 // 12`。仅在交付决策锁定后计算 |
| 如何复查离线执行？ | [调用记录](invocations/)、[首帧与后续延迟](cost.json)、[禁网证据与逐局回放](offline/)、[旧能力复测](regression/) |

训练轨迹从 0 编号，前 80 条压力，后 20 条标准。原始盲测也是压力在前，标准在后，各 300 条。[回放页](../../docs/twin-halls.html)每种模式各自从 1 编号，压力 4 号对应盲测数组下标 3。指令 0、1、2、3 依次为上、右、下、左。

复验只重放已生成的程序。开发阶段由 [start.py](start.py) 和 [develop.py](develop.py) 分发限于本组的训练信息，[evaluate.py](evaluate.py) 抽样并运行原 RGB 工作进程，[select_versions.py](select_versions.py) 决定入选和回退。出题与两位开发者使用独立上下文和目录，共享主机。文件摘要与本地时间可检查归档是否自洽，无法独立证明人或模型看过哪些文件。

## 复测 B 的首帧耗时

下面的命令还原当时允许查看的 V1 训练画面，用 [v2_bench.py](records/B/v2_bench.py) 在八个首帧上各交替测三次，不推进游戏。只比较 V0 与未晋级的 V2。主机负载会影响结果。

```sh
(
cd experiments/crossover
python3 -ISB - <<'PY'
from pathlib import Path
import sys, shutil, tempfile, subprocess
sys.path.insert(0, '.')
from evaluate import visible
from lock import ROOT, obj
with tempfile.TemporaryDirectory() as d:
    p = Path(d)
    shutil.copytree(ROOT / 'records/B', p, dirs_exist_ok=True)
    shutil.copy(ROOT / 'trace.py', p)
    obj(p / 'v1.visible.json', visible('Bv1'))
    subprocess.run([sys.executable, '-B', 'v2_bench.py'], cwd=p, check=True)
PY
)
```
