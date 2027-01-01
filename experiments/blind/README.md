# T30 · 经纬留色

[研究报告](../../docs/32-blind.zh-CN.md) · [事前方案](protocol.md) · [20 局回放](../../docs/silk-crossing.html) · [正式 Skill](../../.agents/skills/play-silk-crossing/) · [汇总数据](summary.json)

## 直接运行

在仓库根目录执行。使用系统 Python 3.14 复核过，求解程序只依赖标准库和导出包内的运行器。每条命令都需要一个尚不存在的输出目录。运行结束后打开输出目录中的 `replay.html` 查看原始画面，`episodes.json` 含每步耗时和终局。

```sh
runner=.agents/skills/play-silk-crossing/scripts/run.py
python3 -ISB "$runner" --task experiments/blind/task --episodes 10 --seed 30010101 --out runs/silk-standard
python3 -ISB "$runner" --task experiments/blind/task --episodes 10 --seed 30010201 --stress --out runs/silk-stress
```

单独安装时，只需复制完整的 `play-silk-crossing/` 和任务目录中的 `task.json`、`judge.py`，按新路径运行同一条命令。受信任的裁判由父进程加载，每局用新工作进程调用 `decide(rgb)`。普通命令没有额外开启下文的父进程隔离。只运行可信的本地程序。

## 复核证据

以下命令均从仓库根目录执行。本组命令不需要 Codex。逐局重跑会同时启动九项研究的复核，性能较低的机器可能超过 G0 的单步两秒时限。

```sh
python3 -ISB experiments/blind/test_blind.py -v
python3 -ISB experiments/blind/analyze.py
python3 -ISB experiments/blind/reader.py --check
python3 -ISB experiments/blind/analyze.py --full
python3 -ISB experiments/blind/traces.py
```

- 单测独立从制样顺序推导各交叉点颜色，检查两档的 64 个开局、像素、可见范围、非法动作、分数及配对抽样。
- 分析脚本校验归档、原始版本与补丁、提案顺序、反馈抽样、训练复核、验证排名、正式包和配对统计。`--full` 还会按原始种子重跑每局，包含未晋级候选，比较轨迹摘要、状态、步数和分数。不同机器的隔离标记和耗时不参与重跑判等。
- [轨迹差异](traces.json)由 `traces.py` 复核。只重跑已存留出集内轨迹摘要变化的配对，区分动作改变和仅说明文字改变，核对[四例双栏回放](../../docs/silk-comparison.html)。开局索引从 0 计，步号从 1 计。
- `reader.py` 从两个原版回放逐步核对织面和可见线槽，补绘最后一手并核对分数。`--check` 比较静态页面，无此选项会重新生成页面。

下列隔离复核使用 Linux x86-64、系统 `/usr/bin/python3`、libseccomp.so.2、Landlock ABI 3 以上及 `/usr/bin/strace`，需允许追踪自己启动的进程。宿主发现另需可用的 Codex CLI。缺少隔离能力会报错。没有 Codex 时可去掉 `--host` 仅检验批量运行。

```sh
python3 -ISB experiments/blind/controls.py
python3 -ISB experiments/blind/offline.py --host
```

[离线报告](offline/report.json) 保留命令、权限探针、进程追踪计数、耗时与宿主扫描结果。原始系统调用日志只在临时目录内核对，结束后删除。复核时重新采集。独立子进程按观测重新给出每步动作与解释。[可见性对照](offline/controls.json) 记录同画面不同隐藏后缀，以及固定供线改变样布的动作。

```sh
python3 -ISB tools/verify.py
python3 -ISB experiments/transfer/test_lab.py -v
python3 -ISB tools/verify_transfer.py --smoke
```

以上是旧版回归命令。[开始前](regression/before.log)和[完成后](regression/after.log)各跑一次。

## 研究档案

- [冻结记录](generator-lock.json) 保存 G0 六个文件、方案和[出题委托](setter.md)的摘要。[任务](task/)中只有公开说明分发给求解者，另发[一帧样例](record/initial.rgb)与[各角色说明](forms/)。[调度脚本](organize.py)负责分阶段分发、共享开局和调用原接口。不要在归档上重新发题或重新选版。
- [record/](record/) 顶层 JSON 是本机时间戳和文件摘要，时间单位为 Unix 纳秒。1、2、3 是三个首版作者。各目录包含基线、首版、抽样依据，B、C、D 子目录分别保存提案、源码、变更说明、补丁、训练结果及复盘。只有 C、D 有反馈文件，本次六份均为空数组。
- [studies/](studies/) 中每个目录是 G0 的一次完整研究，含各分区开局、逐局 CSV、耗时、版本选择与归档。[exports/](exports/) 保留九次导出。正式选版记录见 [selection.json](record/selection.json)。另测未晋级版本的记录在各改写者目录的 `*.discarded.json`，未参与选版。
- [summary.json](summary.json) 中 `final` 表示按 G0 选出的版本，`attempts` 表示全部实际改写。差值按标签左项减右项，`gain` 为新增胜局，`regression` 或汇总中的 `loss` 为退步，`score` 为总分差。跨开发汇总以同一开局为重抽单位。
- 归档允许重跑已写好的程序和分析。开发上下文、生成时的模型采样及独立作者只看授权资料的过程无法靠仓库独立复现。
