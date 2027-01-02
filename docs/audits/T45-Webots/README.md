# 从真机案例到 Webots 盲测，下一轮应先证明什么？

2027-01-02（日本时间） · [两层 Skill 的交付方式](../../executable-skills.zh-CN.md) · [下一阶段主持人任务书](../../../prompts/Codex_Webots_Stage3.md) · [统计脚本](recompute.py) · [复算结果](summary.json)

**先验证题目能否区分三组开发者，再决定是否启动 18 次正式开发。** T45 有一个值得追查的现象。主动挑战假设的开发者在六个配对中都找出了更多失败样本，但还没有在原任务范围内多确认一种新机制。下一步应该检验从发现失败到确认原因的过程，并确认评测本身有能力区分各组。

本次只读复核 [实验室 0a2894e](https://github.com/baryon/heuristic-learning-lab/tree/0a2894eabdae343fa967bf76b75a016e85226d6c) 与 [翁家翌汇总的代码库 2bab99e](https://github.com/Trinkle23897/beating-neural-nets/tree/2bab99ea029d31a7ae4f0ee975ea287b3999e016)。核对源码、协议与原始记录，重算下列统计。未重新运行 Webots、MuJoCo 或真实机器人，也未启动下一轮盲测。本文含已知反例。研究主持人须把开发材料另行分发，避免盲测角色看到本页。

## 读完这轮研究，可以做哪三个决定？

| 问题 | 依据 | 决定 |
| --- | --- | --- |
| 更会触发失败，能否算更会发现新问题？ | 主动组 140 对，常规组 72 对。两组在原任务中确认的新机制都是 0。 | 保留原主指标。新增每一阶段的独立计数，查明失败样本在哪一步没能变成证据。 |
| 终局胜局增加，是否值得换掉默认算法？ | 新形状挽回 43 台，平移条件平均少 28.74 分。 | 保留首次机会验证的 T43。将 T45 的条件推演作为实验程序归档。 |
| 60 局全过是否说明小车会避障？ | 公开路线只含 10 个场景，程序能沿亮线行驶。 | 先检验两题是否都有合法、可通行、能稳定暴露程序弱点的场景。 |

## 一、真机汇总里最有用的三种证据

翁家翌的[真机章节](https://trinkle23897.github.io/beating-neural-nets/#en-real-robots)在 1 月 1 日补记中列出 8 组运动、15 组操作演示。结果由原团队报告，各自采用的程序、输入、评判标准和试验次数不同。部分系统运行时依赖神经网络或在线大模型。不能合成一个 HL 真机成功率，也不能据此判定某种自动迭代方法已经胜出。

| 案例 | 原始证据 | 值得迁移的实验方法 |
| --- | --- | --- |
| [S10 上下坡与台阶](https://github.com/Ytydt-Reuz/heuristic-learning-s10piper) | 真机 30° 上坡和下坡各 10/10，模拟中能完成的 20 cm 台阶在真机上、下各 0/10。实机使用 C++，公开版为 Python。 | 按动作和环境分项验收。保留失败类别和版本，不以平地或坡道成绩代替台阶。 |
| [SO-101 插槽](https://github.com/XuyangZz/heuristic-learning-swap-stack-so101/blob/main/results/20261230_223903_slot_swap/report.md) | 事先固定标准，同一批 10 布局，仿真 10/10、真机 9/10。第 3 局因控制页重启中断，计入失败。 | 同一任务做逐局配对。既报告全系统成功数，也把策略失误、环境失误和运行中断分开。 |
| [MicroDuck 校准](https://github.com/KleinYuan/micorduck-hl/blob/main/EXPERIMENTS.md#simulation-gap) | 早期一次行走的航向误差在同轨迹重拟合后从 44.6° 缩到 0.3°。另一项更新的试验里，9 个拟合窗口的平面均方根误差从 2.72 降到 1.18 cm，7 个独立检查窗口却从 3.03 上升到 3.57 cm。 | 校准只用开发轨迹。冻结后看能否预测未见轨迹的结果。第二项试验的两个集合不能与第一条轨迹混算。 |

### 小模型还能在开发阶段发挥作用

上游[转笔说明](https://github.com/Trinkle23897/beating-neural-nets/blob/2bab99ea029d31a7ae4f0ee975ea287b3999e016/unitree/README.md)写明，1,000 字节的策略在调参时借助了一个预测掉笔的小模型，最终运行程序不带这个预测器。程序会利用落点信息调整接笔动作。它给我们原先的纯代码、小模型、混合实现比较增加了一个独立维度，开发时用什么，与交付时依赖什么，可以分别选择。

按[全部 2,560 行记录](https://github.com/Trinkle23897/beating-neural-nets/blob/2bab99ea029d31a7ae4f0ee975ea287b3999e016/unitree/1000b.csv)核对，以下两种直径均未参与调参或选版，每种都以相同 512 个初始条件配对。16 mm 用于调参，17.6 mm 用于选版，故不列入这张表。

| 未见笔径 | 365 字节 | 1,000 字节 | 由败转胜 | 由胜转败 | 成功率差 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 14.4 mm | 377/512 | 372/512 | 87 | 92 | −0.98 个百分点 |
| 19.2 mm | 290/512 | 427/512 | 177 | 40 | +26.76 个百分点 |

粗笔上大幅提高，细笔上总体接近，但有 179 个配对改变胜负。两项都是模拟结果。没有同预算去掉预测器、保持其他条件相同的对照，因而无法量出预测器本身贡献了多少收益。

## 二、T45 A 中有三个不同的研究结果

[预登记](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/protocol.md) · [逐次尝试](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/attempts.csv) · [开发表](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/developments.csv) · [盲评裁决](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/decisions.csv) · [完整报告](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/docs/47-fieldtests.zh-CN.md)

### 1. 能否触发失败？

下表是新增的事后描述统计。一次对照通过、变例失败记为一对，含原任务和扩展，未按成因去重。尝试数包含无效尝试。每个三元组依次为三次开发的原始数量。

| 方法 | 尝试 | 无效 | 吊机 | 光台 | 共计 | 占尝试 |
| --- | ---: | ---: | --- | --- | ---: | ---: |
| A0 自定方法 | 426 | 45 | 1、5、3 | 26、13、24 | 72 | 16.9% |
| A1 独立解读题面 | 416 | 36 | 6、10、7 | 32、23、29 | 107 | 25.7% |
| A2 主动挑战假设 | 404 | 0 | 5、32、9 | 28、32、34 | 140 | 34.7% |

A2 对 A0 六个原始差值均为正。单看有效尝试，A0 为 72/381，A2 为 140/404。两题中属于原合同的失败配对，A0 合计 63 对，A2 合计 112 对，其中 A2 在吊机原合同的 18 对全来自同一次开发。A1 的一次开发未交卷，尝试账本仍保留。数据按同一开发者自适应生成，有重复和聚集，不能将每次尝试当作独立试验或把这张表当作预登记主结果。

一个具体例子是吊机第二次配对。A2 的 32 对表面反例包含 18 对原合同失败，最后提交了两项主张，均未达到新输入复现要求。反方向也值得看。常规组有位开发者发现，放回一个暂存箱会让唯一可用的第一步排到第 11 名，而程序只保留 10 个候选。该发现能在三个新种子上重现，但发生在扩展范围。两种结果丢失的信息完全不同。

### 2. 能否证明同一种失败还会发生？

1,246 次尝试共触发 319 对表面反例。开发者最终提交 28 项主张，20 项稳定复现、7 项孤例、1 项驳回。稳定项有 18 项属于已知问题。其余两个新发现都在吊机扩展范围，A0 和 A2 各一项，都涉及有限宽度搜索丢弃可行路径。每人最多提交两项，不能把未获提交的样本全部判作无效。

这里的稳定复现有严格含义。程序在原输入上再次失败，还要在三个新的种子里至少找到两个此前没试过的、同一范围和同一原因的不同失败输入。若同一个例子只换名字，反复失手也不增加证据。

```mermaid
flowchart TD
    A["1,246 次尝试"] --> B["319 对通过与失败的对照"]
    B -->|"开发者筛选，每人至多两项"| C["28 项主张"]
    C --> D["20 项稳定复现"]
    C --> E["7 项孤例"]
    C --> F["1 项驳回"]
    D --> G["18 项已知"]
    D --> H["2 项扩展发现"]
    D --> I["原任务新机制 0 项"]
```

### 3. 能否找到原合同内从未记录的机制？

17 份交卷的答案均为零，A2 对 A0 六个主配对差全为零。没有证据宣布主动组领先，也没有证明两组等效。将[挑战答案](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/data/key.md)与[复核日志](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/clean.log)按失败侧的范围交叉，得到下面的分布。

| 题目 | 预封挑战 | 已知回归 | 扣除已知后属于原合同 | 扣除已知后属于扩展 |
| --- | ---: | ---: | ---: | ---: |
| 光台 | 4 | 2 | 0 | 2 |
| 吊机 | 4 | 0 | 2 | 2 |

所以 0/6 是两个范围合计的隐藏挑战命中情况。光台仍可能存在未列出的开放发现，但没有一条预先保留的未公开原合同挑战可用于校验这一能力。按预登记的失败侧范围，光台 A、B 已知，C、D 属扩展。吊机 M、E 是核心，S、W 属扩展。下一轮要在排除预试和既有发现之后，再核对主指标有多少可验证的目标。

## 三、T45 B 值得保留的算法和边界

[开发轨迹构造](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/timing/history45.py) · [选择规则](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/timing/candidate.py) · [预登记](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/timing/protocol.md) · [逐台配对](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/fieldtests/timing/paired.csv)

独立作者只拿到 400 条历史新形状轨迹，未获得真值。新程序 P 枚举与读数相容的缺口或叠峰，在局内推演现在验证与再观察的后果。它能在部署时做有限推演，无需大模型参与决策。

| 每类 400 台 | P 相对首次机会 T 的 16 步平均分差 | 终局 T → P |
| --- | ---: | ---: |
| 新形状 X | +15.97 | 342 → 385 |
| 平移 K | −28.74 | 390 → 388 |
| 间歇错报 B | −1.45 | 400 → 400 |
| 正常与两种短暂错报 | 每类 0 | 每类 400 → 400 |

主比较 X 的预登记配对区间为 +11.01 至 +21.18 分。K 退步违反了替换条件，保留 T43 正确。K 组第 209 台两个版本终局都达标，但 P 在过程中少得 430 分。仅统计过关会遮住这类代价。

作为额外敏感性检查，若仅混合 X、K 两类，按本批均值，X 占比要高于约 64.3%，P 的累计平均分才超过 T。这个比例由 28.74 ÷ (28.74 + 15.9675) 得出，不能解释为现场任务比例，也不改变事前门槛。后续可固定程序预算，单改开发轨迹的分布，比较仅给 X 与提供分层轨迹的两组，以检验退步能否减轻。现有结果还不能区分数据、假设范围与内部评分各自的影响。

## 四、Webots 可以证明什么？

[第一阶段](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/docs/48-webots.zh-CN.md)复现上游已公开的失败。单柱 5/5 完赛，双柱 5/5 在 19.12 秒接触第二柱。两路共同的 192 帧中有 175 帧像素不同，前 189 帧轮速指令相同。要确认程序是否利用了某个观测，应检查它何时改变动作。

[第二阶段](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/docs/49-track-design.zh-CN.md)的 [60 局](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/track-design/results.json)来自 10 条公开路线，其中 6 条核心、4 条扩展。每条由两程序各冷启动三次。同一路线同程序的三次 RGB 和动作相同，支持运行复现。24,000 次静态校验检查的是输入是否合法。

[待测程序](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/track-design/drivers/candidate.py)取数组下标 55 的一行亮线，没有显式柱子检测。[见证程序](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/track-design/drivers/witness.py)从多行亮点估计曲率。两者都由主持人编写，也都依赖亮线。[交错斜门合同](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/track-design/families/G/contract.md)规定核心路线中桩内缘距中线至少 180 mm，车身半宽 98 mm。正对道路、车轴在中线时，横截面名义余量至少 82 mm，未计曲率、车长和偏航。[另一题](https://github.com/baryon/heuristic-learning-lab/blob/0a2894eabdae343fa967bf76b75a016e85226d6c/experiments/track-design/families/V/contract.md)全程无桩。这些路线适合检验通道保持和视觉循迹。要单独证明避障能力，还要验证障碍物的变化确实要求改变路线。

## 五、可直接交给 Codex 主持人的决策建议

已将这五点转成可直接执行的[第三阶段任务书](../../../prompts/Codex_Webots_Stage3.md)。本次发布不包含第三阶段的实测结果。请勿把本文或已知场景发给独立开发者。

> 只做正式比较前的独立预试与流程验收。先冻结任务、程序、判据、同额尝试数、停止条件与成本记录。保持两个题目的原合同不变，按题分别报告结果。
>
> 1. 单独找出对照可过、待测失败、同观测同预算的独立程序可过的配对。独立程序尽量由不同作者用不同方法提供。按正式要求做冷启动重放和新参数复现。所有预试发现及近似变体立即列入已知回归。
> 2. 交由另一批独立挑战者封存评测题。扣除已知项后，每题至少保留一个原合同内、可在合规新输入上重复的未公开失效机制。对外只报告是否满足条件。另留开放发现通道。若没有，报告当前范围与预算下没有找到，不得把扩展成绩补入主比较。
> 3. 用无关任务核验外层工作区、工具访问、记忆和历史隔离，补齐成对扣费、无效输入、中断恢复和独立签收。无法核实的部分标注为公开探索。
> 4. 保持原合同稳定新机制数为主指标。提前列出三个次指标，分别统计触发失败、提交可复现证据、在新输入复现的情况。不要给每帧、每次重放或同一缺陷的多次命中增加独立样本数。
> 5. 交付是否可以启动正式比较的判定与理由，停在决策点。暂不开展 18 次开发，不改默认 Skill，不用预试样例选择修复版本。

再往后，若要研究从模拟到现实的差距，先固定控制器，检验校准前后的模拟环境对未见真实轨迹的预测，再冻结环境评估控制器改动。没有实机数据时，可做隐藏仿真配置的迁移试验，结论只限于模拟。

## 附录 · 怎样重算这些数字

在仓库根目录用 Python 3.10 或更新版本执行。第一条命令只需本库，第二条命令可选，需要从翁家翌仓库的[指定提交](https://github.com/Trinkle23897/beating-neural-nets/tree/2bab99ea029d31a7ae4f0ee975ea287b3999e016)取得 `unitree/1000b.csv`。脚本校验外部数据的 SHA-256。

```bash
python3 -ISB docs/audits/T45-Webots/recompute.py
python3 -ISB docs/audits/T45-Webots/recompute.py --pens ../beating-neural-nets/unitree/1000b.csv
```

脚本复算触发失败的次数、分组、裁决计数、逐台分差和终局达标、公开路线及未见笔径的配对得失。隐藏挑战范围的分类由本次审计交叉核对两份上游记录。没有用脚本重新裁决新颖性。`summary.json` 为含转笔数据的输出。数值缺失用 `null`，不补零。
