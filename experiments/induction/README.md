# T39 · 纸镇夜灯

[研究报告](../../docs/41-induction.zh-CN.md) · [查看全部盲测](../../docs/induction.html) · [事前协议](protocol.md) · [开发者实际拿到的题面](task/task.json) · [入选程序](freeze.json)

## 运行交付的技能

在仓库根目录执行。建议使用与实验相同的 Linux、Python 3.10 以上和 libseccomp.so.2。默认入口固定为第一次独立开发的主动组。去掉 `--stress` 可改为标准档。每次运行会在 runs 下新建目录，写出 episodes.json 和 replay.html。

```sh
python3 -ISB .agents/skills/play-paper-town/scripts/check.py
python3 -ISB .agents/skills/play-paper-town/scripts/run.py --task experiments/induction/task --episodes 10 --stress --seed 5541306653310093208
```

其余组的入口见 [第一次交付](rep1/delivery.json) 和 [第二次交付](rep2/delivery.json) 的 destination。每个交付包是独立版本。使用它们时把命令中的 `.agents/skills/play-paper-town` 换成相应目录。单独安装时仅需一个技能包以及任务目录中的两个文件。只运行可信的 judge.py 和策略。运行中的智能体只接收 RGB 字节。

## 复核

```sh
python3 -ISB experiments/induction/test_task.py -v
python3 -ISB experiments/induction/test_study.py -v
python3 -ISB experiments/induction/verify.py
python3 -ISB experiments/induction/verify.py --full
python3 -ISB experiments/induction/findings.py
```

常规复核按封存顺序检查证据、角色、题目去重和预算。用原始决定重建每帧 RGB、采样通道、预测、控制、可辨识性和全部配对差，核对回放与交付。完整复验还会重放所有训练、验证、盲测，重建每个离线包，在临时目录通过禁网检查与十局复算。需 /usr/bin/python3、/usr/bin/strace 和可用的 Linux 进程隔离。耗时与内存为原始测量，复跑不要求这些值一致。两种复验都读取已归档的独立调用记录，不重新请求模型。最后一条命令核对同样随机读数下的终版一致性、四个出厂筛选反例和各步可辨识台数。

```sh
bash experiments/induction/regression/check.sh
```

此项单独重跑此前项目的回归检查及 T38 复核。原始输出见 [交付前](regression/before.log) 与 [交付后](regression/after.log)。

## 实验记录

- [出题委托](author.md)、[出题原稿](author/)、[完整设备机制和裁判](task/judge.py)、[开发者要求](developer.md)、[共同样本](history.json)、[席位](assignment.json)。私有机制已提交到版本库，开发者只接收自己目录内的材料，内容摘要在各批 packets.json。目录隔离依靠指令，执行程序另有受限进程。
- [封存清单](receipts/)、[盲测前审阅](review.md)、[选版](freeze.json)、[指标](summary.json)、[歧义实例与逐步信息](evidence.json)。每批训练和验证各 100 台、盲测 600 台、离线 20 台。为排除撞题，示范以外所有正式批次的机器按 49 格真值去重，控制目标不同也不能重复。
- [第一次](rep1/) 与 [第二次](rep2/) 结构相同。versions 包含计划、原始程序、成本说明、未采用尝试和自测材料。journal 是计时与摘要。changes 是修订差异。cases 是抽取次序、档位、种子和不可见真值的十六进制编码。results 为逐局记录，按相同下标配对。记录中每个 decisions 元素含一次承诺及理由，visible 按实际取得读数的先后排列。训练反馈可用 study.feedback 原样重建，未交付未测格真值。
- 结果文件名用版本号。A1C 指主动策略 A1 原封不动地接收随机记录，A1B 同理。决策中仍会看到 A 提出的坐标，以 visible 为实际观测。oracle.json 记录全知 D、目标与真值，identifiability.json 逐局记录还相容的机器数。D 不参与开发、导出或选版。
- summary.json 中 reps 按开发次序组织。best 是实际入选版本，modes 下的 comparisons 用入选程序的简称。gains 和 losses 数的是设备，net 用对应指标的分子单位，pp 和 ci 为百分点。未测正确率分母为每台 40 格。equal_weight_pp 按开发等权，区间只在各批内部成对抽取。evidence.json 的 uniform_reference 为只看一台、假设所有非示范表等可能时的相容数倒数均值，未扣除其他抽走的设备，不是精确的联合抽样上界。
- [独立调用](invocations/) 的两份清单分别直接点名技能、只提供任务名称和运行要求。各项目还有其他技能。offline 目录保留每个入选程序逐批原始结果、回放和禁网检查。全部调用与相同种子的禁网轨迹比较。
- [回放页面](../../docs/induction.html) 可保存到本地，用支持 DecompressionStream 的现代浏览器打开。每批设备 001–300 为压力档，301–600 为标准档。先选对照，再点“看歧义实例”，可跳到第一次足以区分两张相容表的主动测量。

## 复验说明

[干净副本完整重放日志](regression/full.log) 记录了在 40f2182 的索引导出上使用 Linux x86_64、Python 3.14.4 的运行结果。另用本地浏览器检查了两次开发、两种档位、七种对照与非空筛选项下的 1,536 个单侧帧，核对已测位置、下一测点、预测数字、错误标记、终局控制与相容设备数。

两个主动首版在自测给策略注入了 math 名字。正式工作进程预载模块，在独立名称空间执行程序，未自动绑定该名字。全部 1,600 次失败均为首步 NameError。详见[盲测前的审阅](review.md)。原始自测输出 [audit.txt](rep1/versions/C1/audit.txt) 有 42 行尾空格，[joint.txt](rep1/versions/C1/joint.txt) 和 [control.txt](rep2/versions/C1/control.txt) 各多一个结尾空行。为核对作者提交的 SHA-256 摘要，原样保留三份日志。它们不随技能交付。
