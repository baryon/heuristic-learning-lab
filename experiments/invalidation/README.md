# T41　纸镇夜灯巡检

[报告](../../docs/43-invalidation.zh-CN.md) · [逐步回放](../../docs/invalidation.html) · [事前协议](protocol.md) · [变化机制](mechanism.md) · [离线 Skill](../../.agents/skills/play-paper-watch/)

## 直接运行

从项目根执行。默认使用 A，即二次确认、主动检验、允许修正光带剖面。终局胜负只依据七行控制中是否至少六行最接近目标。整表正确率、误报和恢复时间见研究数据。

```sh
python3 -ISB .agents/skills/play-paper-watch/scripts/check.py
python3 -ISB .agents/skills/play-paper-watch/scripts/run.py --task experiments/invalidation/task --episodes 10 --stress --seed 4180322780427454930
python3 -ISB .agents/skills/play-paper-watch/scripts/run.py --task experiments/invalidation/task --episodes 10 --seed 4055248122083487853
```

每次运行在 runs 下生成含 episodes.json 和 replay.html 的新目录。新设备使用独立进程。单独安装时只需技能目录及 task 下 task.json、judge.py 两个文件。只运行可信的裁判和策略。压力档能复现 10 局光带形状改变，标准档按种子轮换设备未变、连续错报一两次和光带平移。验收种子与本轮正式 400 台初始表不重叠，两档各 10 局，不能用于估计 400 台的主要结果。

## 重放已封存研究

```sh
python3 -ISB experiments/invalidation/test_policy.py -v
python3 -ISB experiments/invalidation/test_study.py -v
python3 -ISB experiments/invalidation/verify.py
python3 -ISB experiments/invalidation/verify.py --full
```

实验环境为 Linux x86_64、Python 3.14.4。使用 Python 标准库，受限进程需要 libseccomp.so.2，完整离线验收需要 /usr/bin/strace、/usr/bin/python3。常规复核重建变化、信号、反证、估计和配对统计，核对提交、离线包、研究回放及验收证据。完整复验重新执行每个工作进程、核对动作、理由与真实采样序列，再跑独立临时目录的禁网验收。原始执行时间只做记录。完整重放从 6231a60 的干净索引副本执行，包含 T39、T40 的常规复核，见 [full.log](full.log)。

## 证据路径

| 提交 | 归档 |
| --- | --- |
| 9923aba | [研究协议](protocol.md)，固定 A 作为默认交付版 |
| 12c6b58 | [通用巡检程序](policy.py)、[只替换两个开关的变体](variants/)和旧设备校准测试 |
| 9350daf | [主持者实现](study.py)、[变化规则](task/judge.py)、[事前指标](metrics41.py)和校准检查 |
| fa6b3fe | [400 台原灯与配对变化](devices.json)、[额外离线种子](offline-cases.json) |
| 1003c00 | [每步提交](results/)、[逐台统计](scores.json)、[配对总表](summary.json) |
| cde4b62 | [离线包](../../.agents/skills/play-paper-watch/)、[发现、禁网和逐帧证据](offline/) |
| e2b9f10 | [独立检查](audit41.py)和[第 12 次的错误分解](audit.json) |
| 6231a60 | [可离线浏览的研究回放](../../docs/invalidation.html)和[完整复验入口](verify.py) |

阶段先后与 SHA-256 存在 [seals](seals/)。文件以设备下标一一对应，事件从 1 数，回放的设备号为数组下标加一。旧标定帧是第 0 帧。每次测量后提交一帧，起点当次计为第一次机会。第 12 次读取 decisions[start+11]。策略只看本机当前发来的 RGB 字节。设备种子、起点、情形、受影响光带和未来读数均为主机侧数据。

- devices 的 old、K、X 分别是原真值、平移真值、改变形状的真值。kind 区分缺口与叠峰，axis 为 0 时改变行减列方向，为 1 时改变行加列方向。order 是确认后 R 随机取样用的预排顺序。
- results 下各组各情形的 obs 保存实际采样位置与收到的读数，decisions 记录原始请求与理由。R 组的 test 请求会被随机测点替代。动作依次是下一位置、整表、七个控制刻度、状态、采样目的、解释方式、单带旧参数相容数、可行方向掩码。状态 0 监测，1 等待确认，2 正式报警。相容数 −1 表示尚未拟合，方向掩码的低两位分别对应上述两个方向。
- scores 以情形、组、设备下标组织。suspicion、alarm、change、unfit、rejected、restored 为起点起第几次机会，超过 16 次记空。unfit 是在只改一条带前提下排除旧参数，rejected 是主持者独立筛掉旧族 7,056 种组合。唯一性 unique12 和 unique16 允许一条带取任意整数剖面，另一条保持旧值。检验只用首个异常起的测量，未出现反例时不判唯一。F 是旧表不变的静态参照，未运行额外进程。
- summary 的延迟指标由 alarm17、recovery17 两个封顶均值和事件名后缀 _median 的条件中位数表示。errors、loss、bad 分别是每台 16 次累计错格、控制扣分与控制未胜次数的均值。pairs 中 gain、regression、net 为配对台数，pp 和 ci 为百分点。audit 的 loss_delta 为相对静态旧表的累计控制扣分总差，负值表示少扣分。
- 在正式抽样前，计分器的旧参数索引首次自测把真值字典的键误当作两条光带，已改为读取值并复测。独立核查脚本首版要求三次确认组在错报已消失后仍复测，已按实际确认逻辑修正。交付程序初次加载旧工具曾遇到相同模块名的导入冲突，已隔离导入。这些更正没有改动已封存的策略或替换正式轨迹。
- 本轮以仓库原打包器导出。禁网验证两个批次共 580 次决策，逐帧比较源程序、安装包与只接收 RGB 的新进程。另以本地 Codex 扫描验证发现。研究网页可下载后在现代浏览器中打开，使用 DecompressionStream 本地解压。浏览器测试核对了 3,248 个画面以及四个快捷例子、筛选、测点和错格显示。
