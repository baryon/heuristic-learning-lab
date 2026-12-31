# T3 实验档案 · 随机冰湖上的真实败局反馈

[研究报告](../../docs/05-failure-feedback.zh-CN.md) · [本地三栏回放](../../docs/ice-comparison.html) · [事前约定](protocol.md) · [附加诊断方案](../../docs/decisions/failure-diagnostic.md)

## 复算和重跑

在仓库根目录运行。下列两条命令只需要标准库。下载后用浏览器打开 `docs/ice-comparison.html`，可切换地图分布、开发对和结果类型。地图编号和训练反馈索引从 0 开始，操作步数从 1 开始。

```sh
python3 -ISB experiments/failure/report.py
python3 -ISB experiments/failure/viewer.py --check
```

裁判依赖与 T2 相同。完整重跑会根据原种子重新生成地图，执行全部策略，并检查每个轨迹的观测、动作与说明的累计摘要。它不会重新调用开发者或修改封存候选。原机为 Linux x86-64，CPython 3.14.4。核心数少时可减小并行度。

```sh
python3 -m venv runs/ice/venv
runs/ice/venv/bin/python -m pip install -r experiments/failure/requirements.txt
runs/ice/venv/bin/python -IB experiments/failure/test_lake.py
runs/ice/venv/bin/python -IB experiments/failure/study.py rerun --jobs 12
runs/ice/venv/bin/python -IB experiments/failure/diagnostic.py
```

## 如何追溯

- [公开规则](task/task.json)、[环境封装](task/judge.py)、[首版开发说明](record/initial.md)、[改写者说明](record/revise.md)。仿真直接使用 [Gymnasium 1.2.3](https://github.com/Farama-Foundation/Gymnasium/blob/v1.2.3/gymnasium/envs/toy_text/frozen_lake.py) 的 `generate_random_map` 和 `FrozenLake8x8-v1`，自行渲染八行八列的 RGB 画面。各开发对共用真实直行概率，求解者只拿到其范围。
- [分配](record/assignment.json)、[输入与交稿记录](record/development.json)、[初始约定与源码摘要](record/plan.json)、[校准](record/calibration.json)及[封存清单](record/freeze.json)。每个编号对应一份 A，另两个开发者各自从这份首版改写。B、C 后的数字为开发对编号，下划线后的数字为轮次。每份程序旁的研发说明位于 record/ 下。文件修改时间来自主机，无法精确换算模型思考时长或费用。
- 例如第 1 对的 C 在两轮改写前分别拿到 [A1 的败局](record/examples-A1.txt)和 [C1 第一版的败局](record/examples-C1_1.txt)。轨迹记录意图和每次动作之后的位置。开发阶段共用一台主机，访问范围依靠上下文隔离和目录约束。执行策略时单局进程只收画面，所有信息均在结束后才供复盘。
- [逐局表](results/) 中 `cal0`、`cal1` 是用相同校准图和随机数试的两种难度，`train1` 到 `train6` 对应六组独立训练图，`test` 和 `stress` 对应留出组。seed 的高 63 位生成地图，低 63 位控制侧滑。case 是整张地图的 SHA-256。动作回放字段 moves 每三位为一个动作，前两位是行动前格号，第三位是方向索引 0 至 3。按字符串读以保留开头的零。胜记 1，其余记 0。
- [标准组诊断](gaps-test.csv)和[压力组诊断](gaps-stress.csv)记录地图、知道参数时的最优到达概率、每份程序沿轨迹累计的动作价值损失，以及终局格号。后缀 _last 表示终局位置。丢失或非法轨迹仍计主比较失败，辅助诊断仅使用完整轨迹。程序根据随机数独立重建移动，验证每个位置和终局。
- [汇总](summary.json)含全部组别的胜负、同局翻转与区间。正向差值均表示后一个版本较好。按地图重采样时保留六对结果的绑定，跨开发比较另按六对胜率差的方向作符号检验。重复重跑不增加独立开发次数。
