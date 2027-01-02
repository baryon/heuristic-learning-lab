# T47 · 回到失败前，只换一个动作

[研究报告](../../docs/52-rewind.zh-CN.md) · [离线查看每个分支](../../docs/rewind.html) · [主指标](summary.json) · [单次尝试](once.json) · [复核日志](clean.log)

## 拿到任务就运行

以下实验版每个压缩包只需独立解压。包含封存的 Skill 目录、匹配的任务环境、使用说明和启动脚本。保留隐藏的 .agents 文件夹。验收环境为 Python 3.14、Linux、libseccomp.so.2，运行脚本要求 Python 3.10 以上。无需联网、模型推理服务和完整研究仓库。

| 题目 | 离线下载 | 规则与程序 | 标准 / 压力档公开验收 |
| --- | --- | --- | --- |
| A 三带铆接台 | [play-rivet-shuttle.zip](offline/play-rivet-shuttle.zip) | [带内顺序、移动距离和换带费](tasks/A/rules.md) | 3/3、3/3 |
| K 双架影戏 | [play-shadow-stands.zip](offline/play-shadow-stands.zip) | [两架缓存和调片费用](tasks/K/rules.md) | 2/3、2/3 |
| L 双栏中缝签 | [play-gutter-tabs.zip](offline/play-gutter-tabs.zip) | [栏底、中缝与版面上限](tasks/L/rules.md) | 3/3、3/3 |

在任一解压目录内执行以下命令。输出到尚不存在的目录，打开 replay.html 查看图像、动作与解释，读 episodes.json 查看得分和错误。每一步由本地封存代码完成。

```sh
python3 -ISB run.py --seed 0 --episodes 3 --out demo
python3 -ISB run.py --seed 0 --episodes 3 --stress --out stress-demo
```

[包摘要与可解性记录](offline/index.json) · [打包收据与回放](delivery/) · [选型依据](checks/README.md)。交付物是预检前选定的独立参考实现。两档 K 的种子 0 都无解。验收仍要求完整复现失败行为，不保证以后的每局都能通过。

## 重放归档

从仓库根目录进入本目录。使用完整仓库，保留相邻实验目录和 .agents/skills。本地核查不依赖虚拟机、远端服务或重新调用开发者。执行下列命令不会覆盖原数据。

```sh
cd experiments/rewind
python3 -ISB test_desk.py
python3 -ISB verify47.py --replay
python3 -ISB probe.py --replay
python3 -ISB summary.py
python3 -ISB once.py
python3 -ISB preflight_followup.py --replay
python3 -ISB edits.py
python3 -ISB features.py
python3 -ISB viewer.py
python3 -ISB export.py
python3 -ISB delivery.py --new "$(mktemp -d)/kit"
```

- 省略三个 `--replay` 会跳过大批策略和筛选前缀的重跑。verify47.py 仍检查角色账本、材料与封存、工作预算、抽样、门槛、裁决、预检的独立可行性和 18 局打包结果。重放比较图像、动作、解释和终局，耗时按原账本保留。程序验证评审输入和计数，成因解释需结合正文和轨迹复查。
- probe.py 比较交件后的全量干预及开发时同一输入的实际结果。once.py 从同一批干预读出固定选点规则的表现，未用额外回放。features.py 按原裁判重建指定时刻各备选动作的排序依据。viewer.py 用原裁判生成每步状态并核对网页。已安装 Playwright 与 Chromium 时可另用相应解释器运行 `python -IB browser.py` 遍历两个宽度下的每个可选动作。
- export.py 在空目录解压检查三个 ZIP 的文件、运行结果及可行性。delivery.py 使用冻结摘要在新目录打包并与原始程序核对。研究工具不会写入默认 Skill。
- 创建类命令用于实验当时，勿在归档目录运行创建、抽样或写入模式。另开目录，重新独立设题后才能测新的开放发现。

## 资料如何对应

1. [主协议](protocol.md)、[执行细则](freeze.md)、[角色入口](desk.py)、[随机组别](allocation.json)。作者各自只收到[通用任务](author.md)和本题方向。预检和封题见 [checks](checks/) 与 [inputs.json](inputs.json)。每题四个开发身份，0 与 1 配对，2 与 3 配对。B、C 均用 [work.md](work.md) 和开发入口第二节，C 多 [condition.md](condition.md)。每次分发都可由原始摘要回查。
2. [作者](authors/)、[开发](developers/)与[评审](review/)档案按 gzip 压缩 JSON 原样保留。内部每个文件为原文字符串。call-xx.json 含代码、日志和继承工作，ledger.json 含编号、预测、场景、计费和实际反馈。调试脚本只作档案阅读。开发者的精确交件另存同名 .json。举例读取 A0 账本可用 `gzip -dc developers/A0.json.gz | python3 -c 'import json,sys;print(json.load(sys.stdin)["ledger.json"])'`。
3. [后抽种子与交件摘要](confirmation/draw.json)、[分层抽取](confirmation/sample.json)、[逐对门槛](confirmation/gates.json)。各身份的 -pool.json.gz 记录 81 个候选及停止时的前缀。jobs 文件名依次为身份、配对编号、a 对照或 b 变例、b 基线或 r 参考、冷启动编号。配对 0 为原对。后续按 F、H、X 排列，各层最多两对。评审目录内每题 .json 记录代号映射，-decisions.json 为裁决，.md 为原文去除行末空格。正式计数后置执行[来源排除](sources.md)。
4. [可解性程序](oracle.py)、[所有开发触发的单步结果](probe.json)、[逐分支执行记录](branches/)、[一次尝试的独立约定](one-shot.md)。每份分支文件按开发身份与场景对编号索引。替换步 t 和实际动作 u 从 0 计，tape 保存原建议，actual 为实际执行。能找到完整成功路径、只换一步后能成功、成因能否迁移是三项独立结论。
5. 开发结果已知后，另对预检中全部可解失败运行[同样的单步穷举](preflight-followup/summary.json)。[最少干预](edits.json)只查单步全败的 23 个例子。以原裁判和重建的动作排序做迭代加深，按当前新状态下的原策略建议计替换次数。每一步 path 为建议与实际动作。方案在独立工作进程中逐步核对。两项均为事后探索，不改原裁决。
6. [运行环境与自测](history/)保留虚拟机与 Python 版本信息。客体仅接收本角色材料，平台工具、外层记忆和实际模型资源不能完全审计。只作为公开探索，全部输入及近似变体归入回归。[因连接中断产生的缺失](history/interruption.md)由 retention.py 直接封存，不替开发者生成主张。
