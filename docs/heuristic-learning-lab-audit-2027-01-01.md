# Heuristic Learning Lab 方向审查

2027 年 1 月 1 日 · [T27 截点](https://github.com/baryon/heuristic-learning-lab/tree/1357125b56b3817044ef2ed3a7349e8f69cdd274) · [补查至 T29](https://github.com/baryon/heuristic-learning-lab/tree/b1a4dfe6f3858c626f243078bde2ef60fa616242) · 只读审查

**建议把下一轮交付物改成一个由原生成器从陌生任务产出的可运行 Skill。** 项目已经展示了 Codex 改写代码、程序独立运行以及根据观察主动做实验的能力。T9 到 T27 共 19 轮集中在五件工具柜及其检查任务上，占前 27 轮的 70%。这些实验逐渐深入同一类环境。要判断生成器能否跨任务复用，仍缺少一次完整的独立盲测。

## 一、用最初的三个问题验收

[原始任务书](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/prompts/Codex_Heuristic_Learning_Skill_Lab.md#L5-L27)把工作分为开发、执行和复盘。开发时允许 Codex 读日志并生成新源码。执行时由封存的程序独立观察与操作。下一次修改放在批次结束后。

| 要验证的能力 | 当前证据 | 还缺什么 |
|---|---|---|
| 冻结程序能独立完成任务吗？ | 本地原型已跑通。T1 两个导出包在干净目录各跑 10 局，仓库报告复核了 369 个动作。 | 在独立宿主发现、启动并核实运行期无模型调用。通用桌面或网页兼容性需要另测。 |
| 看到失败能让程序更好吗？ | T2 的慢局记录提高效率。T3 的真实败局在两类地图上收益方向相反。T18、T22、T29 有针对性的源码修复。 | 匹配改写成本和所见信息量，区分失败特有信息、普通轨迹与额外改写的效果。 |
| 换了任务，同一生成器还能产出可交付的 Skill 吗？ | T1 在两个自建任务上复用了流程。T17 已引入独立作者设计同类新规则。 | 把独立出题、陌生任务、冻结生成器、导出安装和无模型执行放到同一次验收里。 |

[生成器接口](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/.agents/skills/learn-observable-task/SKILL.md#L7-L22)要求任务包、独立裁判与 RGB 决策函数。Codex 会话负责编程，脚本负责评测、选版与导出。到 T29，[正式目录](https://github.com/baryon/heuristic-learning-lab/tree/b1a4dfe6f3858c626f243078bde2ef60fa616242/.agents/skills)里有一个生成器、一个改进工具和四个 play 包。[目录提交历史](https://github.com/baryon/heuristic-learning-lab/commits/b1a4dfe6f3858c626f243078bde2ef60fa616242/.agents/skills)只有初始提交和 T1 两次。冻结生成器符合设计意图。判断偏离所依据的是后续研究的输入、交付物和指标变化。实验目录中有许多真实可执行的策略，不能仅凭目录未变认定没有生成代码。

[研究进度](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/STATUS.md#L29-L43)从 T4 明确开始追问谁能提出假设、谁能主动取证、谁能发现规律失效。这条线有价值。到 [T27 的任务说明](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/experiments/drift/brief.md)，输入已变成设备序号、旧件编号和铭牌，提交的是实现 start、choose、update 的 Python 文件及说明。它直接衡量检查策略的适应能力。原先的端到端交付能力需要另行计分。

## 二、怎样理解 Tom Yuan 的六个观点

[Tom Yuan 的帖子](https://x.com/tomtommyyuan/status/2138342889935794258)汇总了翁家翌的观点并征求意见。按与项目的关系可分三组。

- **第 3、4 点最值得验证。** 程序本身可以表达学到的规律，代码、提示、权重和技能之间的分工可能变化。由编程智能体反复编写、测试和修订程序，可能形成持续学习。要保存每个版本和失败案例，检查收益是否能留在程序里。
- **第 5 点适合做后续迁移。** 机器人也许能针对眼前情境快速生成控制策略，减少对大规模人工示范的依赖。需要单独评估生成时间、仿真与现实差距、错误成本。
- **第 1、2、6 点是跨度更大的推测。** 对神经网络具身智能公司的判断、小模型会被生成代码替代、代码更适合递归自我改进，都超出了这组实验能证明的范围。

翁家翌在 [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/) 中报告，围棋实验持续迭代同一棋手 300 轮。使用 6.3 Astra 开发的程序在 Pachi 500 留出评测中从 1/512 提升到 384/512，定版测试时关闭了开发模型。作者在 [Learning Beyond Gradients](https://trinkle23897.github.io/learning-beyond-gradients/) 中还强调，保存下来的系统包括策略、反馈、记忆和回归测试。

这给本项目两把量尺。第一把看同一任务上新版本能否长期进步，第二把看换任务后原有生成流程能否再次奏效。T1 至 T27 是研究问题的编号，不能据此推算一个 Skill 连续进化的代数。更高一层的递归改进还需要比较新旧生成器在相同预算和全新任务上的表现。

## 三、从原始记录复核

本次读取 GitHub 上的研究文档、程序接口、目录历史及指定原始数据。下列初始游戏与 T1 至 T3 的计数由 49 份 CSV 重新汇总。未重新训练、重跑全部模拟或独立认证布局。置信区间引用仓库的配对统计。

| 任务 | 对照与结果 | 能得出的结论 |
|---|---|---|
| [Signal Field](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/signal_results.csv) | 规则可解组，两版均为 1,000/1,000。普通随机组 865→952，高密度组 535→819，每组 1,000 局。 | 满分组两版打平，单看这组无法判断学习增益。99% 只适用于预先界定的可解分布。 |
| [Drift Blocks](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/research/drift_results.csv) | 同一批 300 条新序列，完成数 277→292。救回 21 局，新增失败 6 局。 | 净增 15 局。应同步跟踪退步，已查看的评测局不要再作为下一轮盲测。 |
| [T1](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/03-skill-learning-review.zh-CN.md) | 巡灯 270→300，装架 28→167，各 300 局。装架救回 148 局，同时丢掉 9 局。 | 同一评测与打包流程跑通两题。出题和求解来自同一会话。 |
| [T2](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/04-feedback-comparison.zh-CN.md) | 双摆平均步数从一次生成的 91.95，降至只改写两轮的 70.42，再降至同样改写且有反馈的 64.53。 | 带反馈额外节省 5.89 步。训练任务全部成功，提供的是慢局。仅三对开发。 |
| [T3](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/05-failure-feedback.zh-CN.md) | 同样改写两轮，标准组只看规则 1,110/1,800，看败局 1,149/1,800。压力组分别为 156/600 和 146/600。 | 标准组净增 39 胜，压力组净少 10 胜。六对程序共享 300 和 100 张图。 |

T3 标准组中，败局反馈救回 149 局，又丢掉 110 局，六对程序有五对改善。压力组只剩两对改善。胜率差的 95% 区间分别为 −0.83 至 +5.17、−6.33 至 +2.67 个百分点，均包含零。区间描述固定这些程序后更换开局的波动。增加独立开发次数才能进一步判断重新编程的稳定性。[当时提出的普通轨迹对照](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/05-failure-feedback.zh-CN.md#L73)仍值得优先做。

## 四、最值得移植的研究

1. [T17](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/19-synthesis.zh-CN.md) 先封存程序，再由独立作者出题。[T18](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/20-revision.zh-CN.md) 用一次错误预测推动针对性修复。发生故障的设备上，两位开发者分别从 30/1,152 和 12/1,152 改到全对。这里是 192 笔测试订单跨六批复用，缺少无反馈改写对照。
2. [T22](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/24-rediscovery.zh-CN.md) 从具体反例提出旧程序无法表达的新解释，先预测什么现象能区分两种解释，再改程序。下一步可把这一过程写进通用开发流程，测量什么时候有帮助。
3. [T27](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/29-drift.zh-CN.md#L60) 和 [T28](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/30-badges.zh-CN.md#L60) 展示封存程序如何根据读数重新判断风险。[T29](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/31-discover.zh-CN.md) 又把问题交回 Codex，两位开发者都从日志里发现相邻铭牌的关系，提出实验并改了源码。启动分析、交付记录、允许改写的时机仍由研究者安排。

### T29 的一次交叉核对

我按实际取件串与位置读数核对了两位作者各 4 × 540 条历史记录和 160 条确认记录。每个系列首台没有上一枚铭牌，分组时剔除。下表只统计实际检查过旧件的设备。

| 作者 | 旧日志，相邻相同 | 旧日志，相邻不同 | 新实验，相邻相同 | 新实验，相邻不同 |
|---|---:|---:|---:|---:|
| [B](https://github.com/baryon/heuristic-learning-lab/tree/b1a4dfe6f3858c626f243078bde2ef60fa616242/experiments/discover/record/B) | 353/753 | 23/840 | 17/41 | 1/39 |
| [C](https://github.com/baryon/heuristic-learning-lab/tree/b1a4dfe6f3858c626f243078bde2ef60fa616242/experiments/discover/record/C) | 424/915 | 24/985 | 18/41 | 0/40 |

读数与仓库报告一致。两人共用一批确认设备。按仓库的 96 组新种子测评，在相邻相同代表高风险的环境中，改写后每 540 台平均分别多检出 35.71 和 29.39 次。没有不给确认数据的开发对照，尚不能分离追加实验本身的作用。另一项值得保留的发现是，规律反转时，C 如果一味执行当前最优建议，96 条系列中有 85 条完全没有检查关键反例所在的旧件。程序有时得主动寻找能够推翻自己的证据。

## 五、逐轮索引

T1–T3 直接检验生成与反馈。T4–T8 用四轨分拣研究实验设计。T9–T27 属于工具柜及后续的故障检查任务。T28 和 T29 作为补查单列。点击轮次可打开固定版本的研究正文。

| 轮次 | 研究对象 | 审查摘要 |
|---|---|---|
| [T1](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/03-skill-learning-review.zh-CN.md) | 巡灯与装架 | 冻结同一套生成、评测和导出流程，得到两个可运行的包。两题由同一会话设计和求解。 |
| [T2](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/04-feedback-comparison.zh-CN.md) | 双摆 | 相同改写次数下，三对程序都受益于慢局记录。所有组均能完成，衡量的是效率。 |
| [T3](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/05-failure-feedback.zh-CN.md) | 随机冰湖 | 六对程序比较真实败局与无反馈。标准组和压力组收益方向相反。 |
| [T4](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/06-outer-loop.zh-CN.md) | 四轨分拣 | 首次集中检验发现假设、设计实验、失效后修订。见过的变化有改善，陌生变化有退步。 |
| [T5](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/07-query-timing.zh-CN.md) | 实验时机 | 程序决定何时付出停产成本，只有一份程序的平均总分超过完全不查。 |
| [T6](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/08-reversion.zh-CN.md) | 故障自行消失 | 检验复查和回退的条件，结论依赖原来的回退门槛。 |
| [T7](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/09-relapse.zh-CN.md) | 故障复发 | 依据日志改写程序，平均收益掩盖了复发阶段的损失。 |
| [T8](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/10-reserve.zh-CN.md) | 预留实验 | 区分实验内容和时机。查询过早会浪费机会。 |
| [T9](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/11-cabinet.zh-CN.md) | 自动工具柜 | 进入五件工具的重排问题。实验本身改变下一步能看到的状态。 |
| [T10](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/12-tapes.zh-CN.md) | 实验序列 | 分析原有取件方案能排除多少种排列规则，增加同预算随机参照。 |
| [T11](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/13-stopping.zh-CN.md) | 停止条件 | 测量证据足够时能否停查。候选集合内识别成功有明确边界。 |
| [T12](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/14-restart.zh-CN.md) | 选择性重查 | 区分偶然误记和真实变化，检查规则恢复后能否回退。 |
| [T13](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/15-extension.zh-CN.md) | 旧候选失效 | 开发者提出旧库以外的解释，在程序里加入新的记忆。 |
| [T14](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/16-fleet.zh-CN.md) | 八台设备 | 两位开发者在实验前已经全部分对，追加实验无法再提高这项分类准确率。 |
| [T15](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/17-unlabeled.zh-CN.md) | 无编号设备 | 主动实验胜过随机实验。后来核对发现七种规律已在候选表内。 |
| [T16](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/18-shuffle.zh-CN.md) | 交换实验 | 打乱实验与设备的配对仍保留大部分收益，呈现强固定对照的重要性。 |
| [T17](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/19-synthesis.zh-CN.md) | 先封存再出题 | 独立出题者提供四种新规律。两份程序均有 18/24 批通过严格检验，都漏掉按次数排序。 |
| [T18](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/20-revision.zh-CN.md) | 从错单修订 | 开发者提出竞争解释并改写推理程序。针对已知失败的修复很强，代码上限也从 24,000 放宽到 30,000 字节。 |
| [T19](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/21-saturation.zh-CN.md) | 竞争解释成真 | 程序能用反馈改掉首选。一条预先写好的固定实验也可解决这对假设。 |
| [T20](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/22-horizon.zh-CN.md) | 实验长度 | 主动延长实验能区分短实验下无法区分的机制。 |
| [T21](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/23-exception.zh-CN.md) | 单件例外 | 普通订单全对仍会错误确信。改变一件工具即可推翻共同上限假设。 |
| [T22](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/24-rediscovery.zh-CN.md) | 独立改写 | 两位开发者从精选的错单推导逐件上限，设计实验并修改代码。开发上下文已有相关知识。 |
| [T23](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/25-patrol.zh-CN.md) | 无告警巡查 | 研究常规任务没有暴露变化时，有限次主动检查能发现多少故障。 |
| [T24](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/26-followup.zh-CN.md) | 命中后复查 | 优先检查上次故障件的收益主要来自减少恢复后的误报。 |
| [T25](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/27-handoff.zh-CN.md) | 故障直接转移 | 新故障立刻发生时，优先检查旧件反而挤占新件的检查机会。 |
| [T26](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/28-makeup.zh-CN.md) | 补查顺延 | 减少部分换件漏检，同时增加对同件复发的漏检。 |
| [T27](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/29-drift.zh-CN.md) | 复发率漂移 | 程序根据自己选取的检查更新记忆和选择，候选解释和更新算法写在程序内。 |
| [T28](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/30-badges.zh-CN.md) | 铭牌反转 | 沿用两份策略，重新识别已经编码的分组条件。 |
| [T29](https://github.com/baryon/heuristic-learning-lab/blob/b1a4dfe6f3858c626f243078bde2ef60fa616242/docs/31-discover.zh-CN.md) | 发现相邻关系 | 两位开发者分别从旧日志发现遗漏变量、预先设计验证并改写代码。外层研究的启动由研究者安排。 |

## 六、可直接交给 Codex 的下一轮指令

> 暂停新增工具柜变体。下一轮只回答一个问题。给定一个独立作者提供、求解者此前没有看过的 RGB 任务，能否在不改通用生成器的条件下，由 Codex 按训练反馈生成、改写、导出一个可以独立运行的 Skill？
>
> 1. 封存现有 $learn-observable-task 的脚本、模板、说明和预算。由独立出题者提供符合现有公开接口的任务包。求解者只见公开规则、可见画面、允许动作和授权的开发反馈。隐藏裁判实现、留出种子及参考策略。若隔离只能靠指令，明确标注。若原接口不支持任务，报告失败和缺口，另立版本后再用新题测。
> 2. 每次独立开发都从一份首版 A 分出三组。B 只读规则和自身代码，C 看训练败局，D 看不按输赢筛选的随机训练轨迹。三组改写次数和预算相同，C 与 D 匹配可见状态转移数量。事前写下主指标、停止条件、独立开发次数和失败不足时的处理办法。严禁用最终留出集调参。
> 3. C 与 D 在改写前留下可核查的研究记录，包括观察证据、竞争假设、能够区分假设的预测、拟做的实验和判定条件。保存版本差异、未晋级版本、实际结果和取舍理由。把程序更新记忆、切换已有策略、Codex 生成新源码分别记录。
> 4. 在验证集选版后，交付 play 包、清单、独立启动命令和回放。在干净目录中禁止模型和网络访问，运行封存程序。核实仅凭可见观察完成决策和整批运行。对照导出前后的动作和终局。不能验证的项目列为未验证。
> 5. 分开报告能否导出、能否离线执行、反馈能否改善表现。用相同新开局配对，列出新增成功、退步、错误、压力组结果和成本。单独报告独立开发次数和开局数。保留失败结果。对已有 Skill 做回归。提交证据后停止，不自动衍生下一个同环境问题。

**后续再测研究方法本身。** 保留本轮生成器 G0。把 T17 的独立出题、T22 的反例分析和 T29 的事先预测流程做成 G1，在另一批双方均未接触的任务上并排运行。比较每个预算内成功导出的任务数、离线得分、退步和总成本。这样才能判断这段研究有没有提高下一次学习的能力。
