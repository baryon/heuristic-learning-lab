# T2 实验档案

[中文结论](../../docs/04-feedback-comparison.zh-CN.md) · [本地交互图](../../docs/feedback-comparison.html) · [事前约定](protocol.md) · [逐版汇总](summary.json)

## 只复核已保存的数据

在仓库根目录运行。两条命令均使用 Python 标准库，不需要安装仿真器。图表在浏览器中直接打开即可切换标准与压力分布，检查每对开发结果和不同步数上限下的完成率。

```sh
python3 -ISB experiments/feedback/report.py
python3 -ISB experiments/feedback/chart.py --check
```

## 根据原始开局重跑

原机使用 CPython 3.14.4，Linux x86-64，依赖见 [requirements.txt](requirements.txt)。以下命令用独立环境安装裁判依赖。裁判使用 `-IB`，策略工作进程由冻结的 T1 运行器以 `-ISB` 启动，不会导入 Gymnasium。默认复用封存的开局，逐条比对轨迹、动作数与结果。不同硬件上的数值积分可能出现差异。

```sh
python3 -m venv runs/abc/venv
runs/abc/venv/bin/python -m pip install -r experiments/feedback/requirements.txt
runs/abc/venv/bin/python -IB experiments/feedback/test_feedback.py
runs/abc/venv/bin/python -IB experiments/feedback/experiment.py rerun --jobs 12
runs/abc/venv/bin/python -IB experiments/feedback/latency.py
```

## 版本、输入和指标

- [plan.json](record/plan.json) 固定任务、依赖、协议、首版和 T1 脚本摘要。[freeze.json](record/freeze.json) 记录抽取留出集前封存的 13 份程序。两个阶段的时间为 UTC。控制器只能看六行仪表图，详见[任务协议](task/task.json)与[裁判适配器](task/judge.py)。
- A 是公共首版。B 和 C 后面第一位数字为配对编号，下划线后为改写轮次。例如 [C2_2](policies/C2_2.py) 是第 2 对中看过反馈的第 2 版。六个开发上下文只收到自己目录中的文件，见[开发要求](record/developer-brief.md)、[输入与源码记录](record/branches.json)、[首轮反馈](record/feedback-A.txt)与每轮的简短 [说明](record/)。文件时间取自本机，不等于模型计费时长。
- 新开局用系统随机源抽样。[训练](record/train.json)、[标准](record/test.json)与[压力](record/stress.json)各自保存完整种子和初始观测摘要。初值不同的两局可能对量化后的仪表图显示相同的读数。
- [结果 CSV](results/) 每行一局。success 对应 `status=won`。罚步等于 501 减去 score。trace 为每步原始 RGB 帧及序列化动作与说明的累计 SHA-256。mode 记录原机进程限制，重跑时允许主机的限制模式不同。相邻的 JSON 记录策略摘要和完成时间。
- [附加计时](record/latency.json) 在主分析后单独执行。选标准组前 28 局，每局轮换七个版本的执行顺序。计时从发送画面到收到决策，含进程通信，不含启动、仿真和生成图像。该计时不参与选版或主比较。
- [report.py](report.py) 用固定程序的同局差值计算区间。每次重采样都将同一开局中全部程序的结果绑定在一起。另用三对开发各自的方向做符号检验。不能把数百局当成数百次独立开发。

如需新一轮实验，保留本目录不变。新目录需清空原始 record、results 和除 A 外的候选，仅拷贝公共材料。调度顺序为 `prepare`、`feedback A`、分别接收第一轮源码、`feedback C1_1 C2_1 C3_1`、接收第二轮源码、`seal 1 2 3`、`test`。模型提案由独立会话完成，重跑已有源码不产生新的开发样本。
