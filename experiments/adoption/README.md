# T42　纸镇夜灯更新验证

[研究报告](../../docs/44-adoption.zh-CN.md) · [配对回放](../../docs/adoption.html) · [事前协议](protocol.md) · [离线 Skill](../../.agents/skills/play-paper-adoption/)

## 复现实验程序 V

在仓库根目录执行。V 是预先指定的实验版，未满足替换 T41 的双重条件。T41 的[巡检 Skill](../../.agents/skills/play-paper-watch/)保留原样。

```sh
python3 -ISB .agents/skills/play-paper-adoption/scripts/check.py
python3 -ISB .agents/skills/play-paper-adoption/scripts/run.py --task experiments/adoption/task --episodes 10 --seed 3790214717274925774
python3 -ISB .agents/skills/play-paper-adoption/scripts/run.py --task experiments/adoption/task --episodes 10 --stress --seed 1851916623107675111
```

仅需技能目录和 [task](task/) 下的两个文件即可迁移。使用可信的任务与程序。每次执行会在 runs 下新建目录并输出 episodes.json 和 replay.html。控制动作、读数、候选和采用决定均来自本地程序。标准档依次轮换 N、E1、E2、B、K，起始情形由种子决定。压力档为 X。终局按 28 次测量后七行中至少六行最优判胜。研究主指标另按隐藏起点起连续 16 次计算。

这是一个 23,953 字节的纯代码包，学习参数为零。离线验收在临时目录用空环境执行，检查文件访问、网络限制、进程和导出前后的逐帧结果。[标准档](offline/standard/) 10 胜 0 负，[压力档](offline/stress/) 7 胜 3 负。20 张验收初始表互不相同，与 T42 两批共 800 张初始表没有重合。它们从完整生产分布抽取，其中 5 张曾用于 T39 盲测，13 张曾用于 T40 正式样本。离线验收只用于核对导出和运行，未并入确认组统计。[仓库技能发现记录](offline/scan.json)只证明技能可被列出。

## 重放研究

```sh
python3 -ISB experiments/adoption/test_adoption.py -v
python3 -ISB experiments/adoption/verify.py
python3 -ISB experiments/adoption/verify.py --full
```

使用 Linux x86_64、Python 3.14.4 与标准库。受限执行需要 libseccomp.so.2，完整离线追踪还需 /usr/bin/strace、/usr/bin/python3 和 Landlock 支持。默认复核校验封存顺序、T41 源码拼接、抽样范围、每步证据和采用规则，重算得分、配对区间与审计统计，重建离线包并解压核对研究回放。完整模式重启 17,600 个受限进程，逐处比对确定性输出，再执行两批临时目录验收。运行时间只保存首次测量值。配对回放可在支持 DecompressionStream 的浏览器中本地打开。

[完整日志](full.log)来自提交 0cfe0d1 的干净索引副本。六项自测和 510,400 次决策复验通过。另直接运行压力档，再常规复核 T41、T40、T39。静态 F 的 4,400 组控制由裁判直接算出。首次正式运行 44 组均无执行错误。确认组各组耗时的第 95 百分位最高为 570 微秒，单帧最大为 5,973 微秒，含进程通信，不含冷启动。

## 封存与核对

| 提交 | 内容 |
| --- | --- |
| 3473bf9 | [比较协议和替换条件](protocol.md) |
| c18ec1b | [构建与抽样](design.py)、[采用逻辑](adopt.py)、[四份程序](versions/)、[测量扩展](extension.py)、[测试](test_adoption.py)、[运行器](trial.py)、[计分](scoring.py) |
| 04f1b15 | [确认组原表与变化](devices.json)、[离线种子](offline-cases.json) |
| 7fbe55c | 两组 I 的完整轨迹，含与 T41 逐步核对的 2,000 局 |
| a30715d | [四组逐步提交](results/)、[逐台统计](scores.json)、[总表](summary.json) |
| 53c7859 | [离线导出和验证](release42.py)、[验收证据](offline/) |
| 90f8a28 | [独立重建](audit42.py)、[事后分解](audit.json) |
| 0cfe0d1 | [回放生成器](viewer42.py)、[模板](viewer.html)、[复验入口](verify.py) |
| 1c0f205 | [干净副本完整重放日志](full.log) |

[阶段记录](seals/)保存文件摘要与时间。抽样前的封装首版遗漏行目标，第一次旧设备校准没有完成任何一帧。计分后审计器首版误用八字段动作，第一步被新裁判拒绝。[两个失败版本](rejected/)及其修复说明均保留。四种正式规则都没有按成绩改写。

## 如何查一台灯

1. `history` 沿用 [T41 设备顺序](../invalidation/devices.json)，`new` 使用 [本轮设备顺序](devices.json)。回放设备号从 1 起，数组从 0 起。设备 018 对应下标 17。
2. [确认组 X 的 I 记录](results/new/X/I.json)中，`obs[t-1]` 是第 t 次读数，保存从 0 起的行优先位置和亮度。`proposals[t]` 依次存下一格、报警状态、测量目的、模型类型、相容数量、方向掩码、提案串及理由。第 0 帧为完整原表。
3. [V 记录](results/new/X/V.json)、[L 记录](results/new/X/L.json)、[D 记录](results/new/X/D.json)和 I 均有 `decisions[t]`，依次为 49 格采用表、七行控制、采用事件、版本形成步数及近期分差。分差仅在 D 里使用。四份记录的 `common` 逐台一致，它覆盖所有输入 RGB 和共同提案字段。完整重放还会在每个进程里重新生成这些字段。
4. 单台结果在 `scores.json` 的 `new → X → V → 17` 等位置。计分窗为绝对步数 start 至 start+15，含两端。`correct12` 取 start+11。`delta` 是相对静态 F 的累计分差。`damaged` 只计原来正确、被采用表改错的位置，每步重新计数。`recovery17` 未持续恢复时取 17。
5. [审计](audit42.py)直接根据原始证据、上一步提案和各组决定重建每步控制，不调用策略决定函数和研究计分函数。`proofs` 按通过事件计数，`ever_validated` 按设备计数。X 中 `miss_no_time` 和 `miss_not_targeted` 按剩余机会拆分，仅统计第 16 次 I 正确、V 错误的 210 台。另一种按版本状态的拆分与它们交叉，不能相加。
