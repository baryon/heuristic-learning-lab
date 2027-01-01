# T38 · 三个任务，六次独立开发

[任务书](../../prompts/Codex_T38.md) · [事前协议](protocol.md) · [角色分配](allocation.json) · [开发者说明](developer.md) · [设计封存](receipts/design.json)

[研究报告](../../docs/40-routes.zh-CN.md) · [交互回放](../../docs/routes.html) · [分类复核](classification.md) · [未交件草稿处置](runs38/S1/withdrawn/C/README.md)

## 从哪里开始

每项任务按 1、2 重复开发。首次自主组交付目录在仓库根下的 `.agents/skills`，其余分组的实际入口见对应 `delivery.json` 的 destination。运行时仅需成品和可信任务目录中的 task.json、judge.py 两个文件。下列命令从仓库根执行，输出到新建的 runs 子目录，内有 episodes.json 和逐步 replay.html。以下三条命令复现压力验收的 5/10、8/10、8/10。去掉 `--stress` 即为标准档。

```sh
python3 -ISB .agents/skills/play-cloud-gap/scripts/run.py --task experiments/routes/tasks/S --episodes 10 --stress --seed 3833728788180780325
python3 -ISB .agents/skills/play-bead-weave/scripts/run.py --task experiments/routes/tasks/I --episodes 10 --stress --seed 260556384266617145
python3 -ISB .agents/skills/play-loop-print/scripts/run.py --task experiments/routes/tasks/P --episodes 10 --stress --seed 3420523761047130430
```

| 类别 | 原始材料 | 第一次 | 第二次 |
| --- | --- | --- | --- |
| S 部分可见调度 | [云隙测星](tasks/S/task.json) | [S1](runs38/S1/) | [S2](runs38/S2/) |
| I 示范模仿 | [串珠换纹](tasks/I/task.json) · [示范生成](tasks/I/make_demo.py) | [I1](runs38/I1/) | [I2](runs38/I2/) |
| P 确定性规划 | [花带对版](tasks/P/task.json) | [P1](runs38/P1/) | [P2](runs38/P2/) |

## 复核

```sh
python3 -ISB experiments/routes/verify.py
python3 -ISB experiments/routes/verify.py --full
bash experiments/routes/regression/check.sh
```

实测环境为 Linux x86-64、Python 3.14.4、libseccomp.so.2、Landlock ABI 至少 3、支持 C++17 的 c++ 及 /usr/bin/strace。完整复验需允许本机进程跟踪。运行端使用原受限 RGB 工作进程，Python 3.10 以上标准库，无外部服务。重跑可能因机器负载出现时延差异，历史性能以逐局原始记录为准。

- 第一条核对生成器和实验文件摘要、阶段顺序、跨批去重、交接材料、反馈内容、资源门槛、判定、配对区间与总表。第二条另跑题包自测、独立校准、所有正式对局、独立上界、示范动作核算、包重建、临时目录禁网部署和回退测试。第三条复验旧项目。另可运行 `python3 -ISB experiments/routes/failure_probe.py` 检查本机是否在 S1 C2 初始化时尝试加载额外整数运算模块。Python 版本会影响这一行为。复验不会重新创建开发上下文，也不把新测时间写回历史数据。
- 初次实验由主持者在单独临时目录分发文件。`develop.py begin WORK` 生成首版输入，匿名目录名见 [allocation.json](allocation.json)。每位开发者只在自己目录中执行 [submit.py](submit.py)。`develop.py round WORK S1 0` 收存第一组首版并先复制再运行，1 至 3 对应后续轮次。其余编号同理。角色工作目录里的原始反馈可用 [host.py](host.py) 的 feedback 和 [develop.py](develop.py) 的 feedback_at 重建，不在项目中重复保存。已封存的研究请使用 verify.py 复算。
- [common.py](common.py) 排除逐题两档作者 0..99 和主机 100..199 的校准种子、真实布局、I 题场景族，以及所有示范族。示范另用负种子，映射到正式抽样区间外。[校准成绩](calibration.json)不参与比较。[题目委托](author.md)固定客观合规条件。I 首次生成示范时列表拼接出错，[修复差异](tasks/I/repair.patch)保留，修复前没有产生示范。P 的原始图例为对象，原回放器会显示为对象占位符，主持者在开发前[展平成文字](tasks/P/display.patch)，规则和颜色未变。
- [metrics.py](metrics.py) 固定唯一主比较。A、C、R 分别代表自主、固定代码和汇总反馈，R0 与 A0 共享字节，首版计一次。确认只发晋级结果，训练的 `by` 在每档下依次为胜局数与总分。`all_us`、`cold_us`、`first_us` 和 `later_us` 依次是全部决策、冷启动、首个决策、后续决策的 P50 和 P95 微秒值。墙钟为逐局秒数之和，包含并行重叠，CPU 是工作子进程及主机该局处理时间。开发脚本成本另列，某项缺失不据此推断为零。

## 逐次档案的读法

| 路径 | 内容 |
| --- | --- |
| first.json、copies.json | 首版作者和接手者实际获得的文件摘要。A、R 的接手快照逐字节相同 |
| source/、patches/、journal/ | 每次计划、策略、训练与弃用试验、成本说明、相对父版的差异、提交时间与实际消耗 |
| cases/ | 按批次排列的模式、种子、真实标识。组内压力在前、标准在后。离线验收每档用连续十个种子 |
| results/ | 同批相同程序只执行一次，用策略 SHA-256 命名，行号与 cases 对齐。训练帧为 zlib 压缩后再 base64 编码的 RGB，向开发者分发时去除压缩层 |
| decisions/、return*.json | 父版、是否晋级、连续未晋级次数、停止位及各组收到的反馈摘要 |
| shortlist.json、selection.json | 验证名单、独立选择、版本名到盲测策略字节的映射。共同封存见 [freeze.json](freeze.json) |
| baseline.json、packages/、offline/、delivery.json | 基线预验收、导出版本、逐批执行记录、临时损坏与超时故障注入、最终入口及回退 |
| maxima.json、diagnosis.json | 事后上界、见证动作与差距。S 的上界利用未揭示未来。I 的动作一致性读 agreement.json。S 的早期动作条件续局读 prefix.json |

[汇总表](summary.json)的 studies 按六次开发组织。outcomes 按原始版本名展开，统计总执行量时按同批相同源码去重。comparisons 的方向为 plus 减 minus。unchanged_points 只累加同胜或同负开局的分差。aggregate 先在题内平均，再等权汇总。所有比较保留回退前的入选版本。

## 审计说明

- [S1 弃稿](runs38/S1/withdrawn/C/)未交件、未评测，原始输入与时间预算沿用，模拟额预扣。后续正式 C2 的执行异常可用 [failure_probe.py](failure_probe.py) 在同版 Python 下定位。所有训练和确认失败保持零分。
- [P1 R2 的辅助脚本](runs38/P1/source/R2/lower_bound.py)原件末尾多一个空行。全批 `git diff --check` 会提示这一项，保留原字节便于核对提交摘要。脚本不在运行包中。
- [各次调用任务清单和结果](invocations/)记录在两个独立项目集合中执行的显式与自然语言请求。实际使用的每个项目包含三项任务技能及其他技能。可在仓库根执行 `python3 -ISB experiments/routes/calls.py` 复核两个清单下的执行结果。原始 Codex 发现记录位于各次开发的 discovery/ 目录。无须联网重做调用即可核实执行轨迹。
