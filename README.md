# heuristic-learning-lab

**项目最终目标是交付一个可复用的 Meta-HL Skill。** 让 Codex 面对陌生问题时，自主理解任务、提出假设、生成实验、发现未知失败、选择算法、按需训练小模型，并交付能独立离线运行的任务 Skill。

**研究的交付物有两层。** 外层 Skill 指导 Codex 研究陌生任务、设计测试、选择算法和打包。内层 Skill 是解决某个具体任务的可执行程序。每一步由本地代码决定，按需要携带小模型。研究档案解释它测试过什么、在哪些情况下仍会失败。

[两层 Skill 怎样工作](docs/executable-skills.zh-CN.md) · [给 Codex 的开发入口](.agents/skills/develop-executable-skill/SKILL.md) · [可复现的打包示例](experiments/skill-delivery/README.md)

| 我想做什么 | 直接入口 |
| --- | --- |
| 给 Codex 一道新题 | `用 $develop-executable-skill 研究这个任务，交付可离线运行的 Skill 和复核证据。` 当前工具接受可信的本地 RGB 任务包。 |
| 运行已经解决的题 | [纯代码的双馆巡签](.agents/skills/play-twin-halls/SKILL.md) · [带 1,408 个学习参数的供水程序](.agents/skills/play-delta-water-pacts/SKILL.md) |
| 核验三个打包路径 | 在仓库根目录运行 `python3 -ISB experiments/skill-delivery/verify.py`。已验证的 18 次配对均与源码行为相同，含失败局。 |
| 继续当前研究 | **[T48 一次选点](docs/53-oneshot.zh-CN.md)** · [下一轮验证设计](experiments/oneshot/transfer.md) · [状态](STATUS.md) · [研究日志](docs/research-log.zh-CN.md) |

## 当前要解决的问题

**只有一次机会，怎样选对时刻和动作？** [T48](docs/53-oneshot.zh-CN.md)在潮报合批、升降笼调度和温室灌溉三道新题中连续抽取 144 个开局。80 个失败中有 40 个可解，其中 34 个可一步挽回。自主选点与增加未来约束提示的两组各救回全部 34 个，首次分歧加随机回退救回 11 个。两组同时误判无解开局 W31。保留“未证”状态有助于避免把通过必要条件当成可行性证明。

本轮为公开预试，维持外层默认入口。下一步建议检验干预证据能否帮助 Codex 在规则变化后自行修订程序，并控制原胜局退步。三份实验版来自开发前锁定的参考程序。解压后运行 `python3 -ISB run.py --episodes 3 --seed 0 --out demo`。

[994 个单步分支的交互回放](docs/oneshot.html) · [完整记录与复核](experiments/oneshot/README.md) · [潮窗联算 ZIP](experiments/oneshot/offline/play-tidal-windows.zip) · [山顶升降笼 ZIP](experiments/oneshot/offline/play-summit-lift.zip) · [温室灌溉 ZIP](experiments/oneshot/offline/play-greenhouse-canal.zip)

## 此前的干预研究

**只改一个动作，再让程序自行继续，能救回多少失败？** [T47](docs/52-rewind.zh-CN.md)在装配、缓存和排版三道新题上检验这一方法。开发者定向构造的 68 个失败里，65 个有单步解。事后检查均匀预检中 56 个可解失败，只有 36 个有单步解。能否在有限预算内选到有效的干预位置，仍需陌生任务验证。

两组各六位开发者都实际用了重放工具，五对完整开发全部打平，一份因连接中断缺失。11 份正式交件共确认六种不同机制。暂不强制使用重放。三个可下载的实验版均含启动脚本、冻结程序和配套任务。解压后可运行 `python3 -ISB run.py --episodes 3 --seed 0`。

[1,100 个替换分支的交互回放](docs/rewind.html) · [复核命令与原始记录](experiments/rewind/README.md) · [三带铆接台 ZIP](experiments/rewind/offline/play-rivet-shuttle.zip) · [双架影戏 ZIP](experiments/rewind/offline/play-shadow-stands.zip) · [双栏中缝签 ZIP](experiments/rewind/offline/play-gutter-tabs.zip)

**哪一步还来得及挽回？** [T46](docs/51-divergence.zh-CN.md)由两位作者分别设计分拣和排产新题，四位独立开发者提出 48 对测试。35 对触发失败，只有 17 对在第一次动作不同的那一步失去所有成功路径。回到失去机会前只改一步、再恢复原程序，34 对可以挽回。这个位置由完整搜索定位，复杂环境还需检验替代方法。

**暂不增加硬性报告要求。** 常规组与额外要求写首次动作分歧、共同历史及局部干预的组，在分拣题各确认 2 种稳定机制，排产题分别为 2 和 0。每题只有一次配对开发，尚不能推断一般收益。两份参考策略都已交付离线实验版，原有生成器和默认程序保持冻结。

[35 对逐步回放](docs/divergence.html) · [原始账本、复算与启动方法](experiments/divergence/README.md) · [三色珠工坊](experiments/divergence/delivery/S/play-bead-shift/) · [五匣分拣台](experiments/divergence/delivery/M/play-shuttle-sort/)

**程序从未遇到过的失败，谁来发现？** [T45 与 Webots 详细审计](docs/audits/T45-Webots/README.md)对照翁家翌的真机汇总，复算了我们 1,246 次测试尝试。主动找反例组在 404 次尝试中触发 140 对失败，常规组在 426 次尝试中触发 72 对。两组在原任务范围内确认的新失效机制均为零。触发更多失败和解释一个此前未知的问题，仍需分开衡量。

**Webots 第三阶段完成，暂不开 18 次正式开发。** 48 对公开预试有 15 对触发失败。4 项交件均重复触发，2 项获得成功见证并通过匿名复核。交错斜门仅确认扩展机制，长短拍回湾确认一项原合同机制。模型平台外层隔离和长期保密尚未通过审计，独立秘密挑战未测。所有本轮输入与同源变体归入公开回归。

[完整报告](docs/50-track-pilot.zh-CN.md) · [同步相机和轮速回放](docs/webots-pilot.html) · [原始记录与复算](experiments/track-pilot/README.md) · [原任务书](prompts/Codex_Webots_Stage3.md)

每轮研究收尾都要回答三个问题。发现了什么可跨任务复用的学习方法？哪些有证据值得纳入外层 Skill？怎样在陌生任务上验证收益与代价？

<details>
<summary>研究起点与前 45 轮的演进</summary>

本项目从翁家翌的 [Heuristic Learning 实验](https://trinkle23897.github.io/beating-neural-nets/) 和 [5 KB 机器人挑战](https://x.com/Trinkle23897/status/2138156935421755597) 出发，调查九份公开实现，复测相机标定对控制程序的影响，并在两款原创游戏和两项自建任务中检验可执行 Skill。项目还用双摆和随机冰湖比较不同的反馈方式，用装架实验检验初始假设和环境变化怎样影响策略选择。四轨分拣实验进一步追踪开发者怎样发现假设、设计有成本的实验，以及在规律失效时改写程序。自动工具柜实验检验程序怎样选择、停止与重启实验，以及原有解释失效后怎样提出新规律。随后冻结生成器，在独立出题的「经纬留色」上盲测 Skill 的导出与离线运行。在三个陌生任务上比较了原流程与加入反例分析、定量预测的改写流程，又让九位作者估计各自的改写能否在新样本上胜出。随后用七对独立评审检验追加证据能否帮助拒绝退步版本，再比较主动找反例、随机验证和仅重新思考。六位设计者自主划分风险层，检验固定预算内能否更准确估计改写的整体收益。随后以供水为例，检验 Codex 自主选择实现方式后能否交付含小模型的技能。再将选型流程冻结，交给独立开发者在新题中与固定纯代码路线比较。在三道独立新题上分开检验开放选型与逐局反馈后，转向从历史测量中提出假设、在新设备上选择实验。记录截至 2027 年 1 月 2 日。

</details>

## Webots · 从公开记录到可重放的闭环驾驶

[第二阶段](docs/49-track-design.zh-CN.md)共复核 15,009 帧驾驶画面，逐帧轮速一致。两套题都已有同预算的可行性见证。V53 上待测程序最大偏离中线 112 毫米，见证程序约 79 毫米。V1 上两者顺序反过来。[第三阶段](docs/50-track-pilot.zh-CN.md)进一步分离了首次输入变化、动作变化、任务失败和可行性见证。

[交错斜门](experiments/track-design/families/G/contract.md) · [长短拍回湾](experiments/track-design/families/V/contract.md) · [逐局证据](experiments/track-design/public/) · [第一阶段报告](docs/48-webots.zh-CN.md) · [双路相机回放](docs/webots-z00.html)

单柱与双柱前 192 帧中有 175 帧画面不同，左右轮速只在最后三帧不同。完整保留 2,130 帧 RGB，隔离回放后每个动作都与实测相同。上游柱子按车身几何判定接触。这项验收可用于规划下一阶段，不计为新的自主发现。

[世界与控制器摘要](experiments/webots/source.json) · [逐次记录](experiments/webots/records/) · [干净副本复验](experiments/webots/recheck.log)

## T45 · 自己发现反例与选择验证时机

两题各做三次配对。18 次开发共记录 1,246 次尝试，17 份交卷，吊机题的一次解读组提交因中断缺失。六个主配对差都是 0。光台题的稳定发现都已公开，吊机题的两条新机制只在扩展中通过复核。一个反直觉的例子是放宽堆高，原方案仍能用，有限宽度搜索却把可行路径挤出了保留名单。

另由新开发者在历史可见轨迹上选定验证时机。400 台新形状设备上，条件推演 P 对首次机会 T 的配对均分差为 +15.97，95% 区间 [+11.01, +21.18]。P 对随机等待精确期望多 27.98 分。平移上的退步触发保留条件。P 已独立离线交付，默认控制仍用 T43。

[任务书](prompts/Codex_T45.md) · [阶段审计](docs/audits/T38-T44/README.md) · [A 的裁决](experiments/fieldtests/decisions.csv) · [B 的复核](experiments/fieldtests/timing/README.md) · [离线实验版](.agents/skills/play-paper-window/)

## T44 · 等提案稳定再验证，值得吗？

保留 T43 的测量预算和选点规则，把主动验证推迟到两个新位置的读数都没有改变提案。另用历史数据校准随机等待组，并逐一重放每个可行时刻。

**400 台新形状设备上，等待稳定让第 16 次整表正确数从 128 台增至 155 台，但平均累计分差为 −2.95 分，配对 95% 区间为 −6.53 至 +0.56。** 等待未显示控制收益。保留首次机会就验证的 T43 基线，等待版独立交付。

[研究报告](docs/46-probe-timing.zh-CN.md) · [切换改测时刻](docs/probe-timing.html) · [事前协议](experiments/probe-timing/protocol.md) · [数据与复验](experiments/probe-timing/README.md) · [等待稳定实验 Skill](.agents/skills/play-paper-timing/)

```sh
python3 -ISB .agents/skills/play-paper-timing/scripts/run.py --task experiments/probe-timing/task --episodes 10 --stress --seed 842223725000649424
python3 -ISB experiments/probe-timing/verify.py
```

## T43 · 能否主动挑一个位置，验证自己的假设？

纸镇夜灯的旧标定和新提案在某些位置给出相同预测，测这些位置很难决定是否采用新表。保留原来的 28 次预算和验证条件，允许程序把一次普通测量改到分歧格。

**400 台新形状设备上，定向换点比原验证路线每台平均多得 21.345 分，第 16 次实际采用表全对的设备从 29 台增加到 113 台。** 逐一重跑 11,983 条替换路径后，定向组也比随机换点期望高 17.355 分。代价是后台提案全对的设备从 265 台降到 254 台。

[研究报告](docs/45-probe.zh-CN.md) · [回放与逐格换点结果](docs/probe.html) · [事前协议](experiments/probe/protocol.md) · [实验数据与复验](experiments/probe/README.md) · [定向验证 Skill](.agents/skills/play-paper-probe/)

```sh
python3 -ISB .agents/skills/play-paper-probe/scripts/run.py --task experiments/probe/task --episodes 10 --stress --seed 1134373133306546752
python3 -ISB experiments/probe/verify.py
```

## T42 · 先验证再采用，能降低修订的代价吗？

固定 T41 的报警、测点和候选表，改变哪张表实际控制设备。400 台新灯出现光带新形状时，先在另一格验证上一步提案，让 96 台避免受损，另有 12 台新增受损。受损指连续 16 次的累计得分低于一直使用旧标定。

**受损率从 32.25% 降至 11.25%，但每台平均少得 25.915 分。** 到第 16 次，210 台灯仅在立即采用组恢复了整表。其中 184 台还有机会测量新旧表预测不同的格子，原程序却没选中。保留 T41 默认版。T42 的验证版单独提供，方便复验。

[研究报告](docs/44-adoption.zh-CN.md) · [配对回放](docs/adoption.html) · [事前协议](experiments/adoption/protocol.md) · [数据与复验](experiments/adoption/README.md) · [验证实验 Skill](.agents/skills/play-paper-adoption/)

```sh
python3 -ISB .agents/skills/play-paper-adoption/scripts/run.py --task experiments/adoption/task --episodes 10 --stress --seed 1851916623107675111
python3 -ISB experiments/adoption/verify.py
```

## T41 · 发现旧模型失效之后，能把它修好吗？

同一盏灯在未知时刻改变光带形状，程序只看到自己选的测点。400 台灯分别经历正常、短暂错报一次或两次、光带平移、形状改变五种情形。程序可以复测、报警、修改预测，也能撤销误改。

**面对新形状，从变化起第 12 次测量，主动组恢复 153/400 台，随机组恢复 68/400 台，净差 21.25 个百分点。** 两次确认能挡住单次错报，但遇到连续两次相同错报，400 台全部误改，直到回查才撤销。程序使用事先编写的剖面修正规则，更新仅在局内生效。

[研究报告](docs/43-invalidation.zh-CN.md) · [报警与修复回放](docs/invalidation.html) · [事前协议](experiments/invalidation/protocol.md) · [实验数据与复验](experiments/invalidation/README.md) · [纸镇夜灯巡检 Skill](.agents/skills/play-paper-watch/)

```sh
python3 -ISB .agents/skills/play-paper-watch/scripts/run.py --task experiments/invalidation/task --episodes 10 --stress --seed 4180322780427454930
python3 -ISB experiments/invalidation/verify.py
```

## T40 · 根据新读数再选测点，能多认出多少台灯？

固定 T39 的同一份推断程序，让它在两条初始记录之后追加 2、3、4 次测量。动态组每次都能等新读数出来再选下一格，预排组一次定完所有测点。两组第一步逐台相同。

**追加三次时，压力档动态组恢复 1,104/1,200 台，预排组 900/1,200 台，相差 17.00 个百分点。** 在完整压力总体上，即使预排方知道全部合格名单并能穷举最优位置，最高也只能达到 85.96%，动态程序达到 92.00%。只测两次时，动态程序低于该上限 2.63 个百分点。

[研究报告](docs/42-adaptivity.zh-CN.md) · [切换预算与对照的回放](docs/adaptivity.html) · [事前协议](experiments/adaptivity/protocol.md) · [数据与复验](experiments/adaptivity/README.md) · [完整总体结果](experiments/adaptivity/population.json)

```sh
python3 -ISB experiments/adaptivity/verify.py
```

## T39 · 同样测七次，自己选位置能多认出多少台灯？

六位独立开发者分别从 24 张历史测量表中发现两条对角光带叠加的规律。每台新灯只给两条初始读数，允许再测七个位置。每次测量前必须先预测全部 49 格。

**压力盲测 600 台，主动组全部恢复，随机组 433 台，被动组 354 台。** 两次独立开发中，主动组比随机组分别多恢复 89 台、78 台。把同一份主动程序改接随机记录后，它与独立随机组在两档共 1,200 台设备上的终版预测逐格相同。两份主动首版都曾因模块名称未绑定而执行失败，全部按零分保留。这轮设备规律稳定，尚未测试环境改变后的自我修正。

[研究报告](docs/41-induction.zh-CN.md) · [逐局交互回放](docs/induction.html) · [事前协议](experiments/induction/protocol.md) · [失败与选版](experiments/induction/review.md) · [数据与完整复验](experiments/induction/README.md) · [纸镇夜灯 Skill](.agents/skills/play-paper-town/)

默认入口使用第一次主动组的入选版。以下命令复现十局压力验收并复核配对证据。

```sh
python3 -ISB .agents/skills/play-paper-town/scripts/run.py --task experiments/induction/task --episodes 10 --stress --seed 5541306653310093208
python3 -ISB experiments/induction/verify.py
```

## T38 · 自主选型和逐局反馈各能多赢多少？

三位出题者分别设计了部分可见的相机调度、提供示范的串珠任务和完全可见的花带规划。每题独立开发两次，比较自主选型、固定纯代码和只看汇总的修订。六次验证全部封存后，在 3,600 个新开局上配对盲测。

**三题等权，压力组自主选型比固定代码高 0.44 个百分点，逐局反馈比只看汇总高 0.22 个百分点。** 差异全部来自测星。串珠和花带各组都拿到了每局可得的最高分。六位自主作者都选择了纯代码，尚未检验到切换路线的收益。37 次修订只有一次晋级并交付。保留了 130 局运行失败和一份交件前停用的草稿。

[研究报告](docs/40-routes.zh-CN.md) · [对照回放](docs/routes.html) · [逐轮数据与完整复验](experiments/routes/README.md) · [三组比较设计](docs/skill-representation.zh-CN.md) · [T38 原始任务书](prompts/Codex_T38.md) · [T36–T37 审计](docs/audits/T36-T37/README.md)

默认使用每题第一次自主开发的成品。[云隙测星](.agents/skills/play-cloud-gap/) · [串珠换纹](.agents/skills/play-bead-weave/) · [花带对版](.agents/skills/play-loop-print/)

在根目录体验测星的十个压力开局，或复算六次开发的选版与比较。

```sh
python3 -ISB .agents/skills/play-cloud-gap/scripts/run.py --task experiments/routes/tasks/S --episodes 10 --stress --seed 3833728788180780325
python3 -ISB experiments/routes/verify.py
```

## T37 · 供水用了小模型，双馆巡签还需要吗？

两辆车共用一个遥控器，16 步内要在两座展馆签满至少 11 个点。自主选型组看到完整地图和确定的移动规则后选择了纯代码搜索。固定纯代码组独立写出了另一份程序。

两组在 600 个盲测开局中都赢了 **498 局**，最近点基线赢了 201 局。独立穷举确认，余下 102 局均无法获胜。两组有 428 局走法不同，逐局得分都达到上限。冻结流程在一道新题上完成了交付，尚未观察到自主选型相对固定纯代码的优势。

[研究报告](docs/39-crossover.zh-CN.md) · [同步回放 600 局](docs/twin-halls.html) · [主交付 Skill](.agents/skills/play-twin-halls/) · [固定路线成品](experiments/crossover/control/play-twin-halls/) · [原始证据与复验](experiments/crossover/README.md)

在仓库根目录执行以下命令可运行十个压力开局并复验研究。

```sh
python3 -ISB .agents/skills/play-twin-halls/scripts/run.py --task experiments/crossover/task --episodes 10 --stress --seed 6319857062607532158
python3 -ISB experiments/crossover/verify.py --full
```

## T36 · 小模型能帮供水程序多赢几局吗？

让 Codex 根据具体任务的失败记录和资源限制，自主选择**纯代码、小参数模型或混合方案**。开发阶段可以编程、训练和改写。正式运行时，封存的程序和可选的本地小模型独立完成任务，全程无需大模型决策。

[研究设计](docs/skill-representation.zh-CN.md) · [T36 原始提示词](prompts/Codex_Adaptive_Skill.md) · [T30–T35 审计](docs/audits/T30-T35/heuristic-learning-review-T30-T35.md) · [600 局数据与复核](docs/audits/T30-T35/)

首次实验已完成。规则负责短程规划，1,408 个学习参数估计剩余库存价值。盲测压力组从 130 胜增至 133 胜，标准组从 227 胜增至 235 胜，各 300 个相同开局。两组配对区间都包含零。仅验证本题交付，尚未证明选型方法能迁移。

[研究报告](docs/38-adaptive.zh-CN.md) · [回放成败](experiments/adaptive/replay.html) · [独立运行 Skill](.agents/skills/play-delta-water-pacts/) · [选择与打包入口](.agents/skills/build-adaptive-rgb/) · [实验复核](experiments/adaptive/README.md)

在仓库根目录执行以下命令，分别体验压力开局和复算研究结果。

```sh
python3 -ISB .agents/skills/play-delta-water-pacts/scripts/run.py --task experiments/method/tasks/1 --episodes 10 --stress --seed 8769062272215625222
python3 -ISB experiments/adaptive/verify.py
```

## 持续学习与研究方向审计

- [T45 与 Webots 研究审计](docs/audits/T45-Webots/README.md)　从真机案例到逐次开发数据，检验局部收益、未见条件和评测区分度，附独立复算脚本。
- [Webots 第二阶段验收](docs/49-track-design.zh-CN.md)　复核两类场景、公开驾驶轨迹和隔离边界。
- [Webots 第一阶段复现与估价](docs/48-webots.zh-CN.md)　保存两路逐帧相机输入、轮速、姿态和复核工具。
- [T45 自主发现反例与选择验证时机](docs/47-fieldtests.zh-CN.md)　含两题独立开发记录、配对盲审、离线程序与完整重放。
- [T38–T44 研究方向审计](docs/audits/T38-T44/README.md)　区分开发者发现漏测与程序选择测点，附 4,800 局探索性复核和适用边界。
- [T36–T37 研究方向审计](docs/audits/T36-T37/README.md)　核对成品、反馈与自主选型的证据，附离线复核脚本。
- [T30–T35 研究方向审计](docs/audits/T30-T35/heuristic-learning-review-T30-T35.md)　检查跨题生成、选版和可达上限。
- [从改进一个 Skill 到改进学习方法](docs/continual-learning.zh-CN.md)　对照 Tom Yuan 的六个观点和翁家翌的围棋实验，区分运行时适应、源码改写与生成器改进。
- [T1–T29 研究方向审计](docs/heuristic-learning-lab-audit-2027-01-01.md)　逐轮索引、原始数据复核、证据边界，以及可直接交给 Codex 的下一轮实验指令。审计截止于 T29。

## 研究正文

1. **[5 KB 的程序能学会机器人操作吗？](docs/01-heuristic-learning-study.zh-CN.md)**　从原帖和 INTACT-Zero 真机演示出发，比较九份实现，复测相机标定，讨论这些证据能否回答有关 JEPA 的问题。
2. **[怎样让 Codex 从失败中生成可执行 Skill？](docs/02-skill-learning-plan.zh-CN.md)**　用网格推理和落块实验说明如何改进程序、怎样检验 99% 目标，以及下一阶段怎样测试跨任务自动生成。文末附可复制的启动提示词。
3. **[程序多赢了 57 局，为什么还要看它输掉的 73 局？](docs/03-skill-learning-review.zh-CN.md)**　从巡灯和装架两项新任务回看执行、改进与跨任务复用，分解新版的收益和退步。
4. **[程序能自己发现该相信哪条经验吗？](docs/04-inductive-bias.zh-CN.md)**　回应 Eric Xu 的归纳偏置观点，核对 365 字节转笔程序，用 4,800 个新开局检验初始假设、反馈内容与换环境后的退步。

[调查档案](docs/investigation.zh-CN.md) · [研究报告 PDF](docs/JEPA_5KB_Research_2026-12-31.pdf) · [游戏实验分析](docs/games.zh-CN.md) · [运行指南](docs/game-guide.zh-CN.md) · [研究过程与证据索引](docs/research-log.zh-CN.md)

## T35 · 130 局验证，怎样分配才估得准？

六位设计者为 11 份改写分配验证名额。多抽容易改变胜负的开局，再按各层在总体中的占比加权，净胜率差的均方根误差从 1.540 降至 1.510 个百分点。设计者采纳的 6 份改写中有 5 份在后续标准开局退步，6 份合计少赢 37 局。

[阅读研究报告](docs/37-strata.zh-CN.md) · [试着分配 130 个名额](docs/strata.html) · [实验设计与复核](experiments/strata/README.md)

## T34 · 找到了反例，就能选对版本吗？

40 份候选里有 11 份在训练中胜出，最终其中 5 份在多数批次退步。18 位评审先写下失效假设和开局排序函数，再分组验证。同样 1,430 次配对，主动组找到 49 个反例，随机组找到 36 个，但两组都误收 1 份退步、错过 1 份改进。

[阅读研究报告](docs/36-challenge.zh-CN.md) · [比较 11 份改写](docs/challenge.html) · [实验设计与复核](experiments/challenge/README.md)

## T33 · 盲评能拒绝退步版本吗？

21 份改写中有 9 份在多数测试批次上退步。看过追加 130 局的评审误收 1 份，只重新思考的评审误收 0 份，两组各错过 4 份改进。九份退步版本在训练中就都没胜出，仍需专门检验评审能否识别训练成绩带来的误导。

[阅读研究报告](docs/35-review.zh-CN.md) · [比较两组判断](docs/review.html) · [分组记录与复核](experiments/review/README.md)

## T32 · 再看 130 局，预测会更准吗？

三道题各做三次独立改写。每位作者在追加样本前后各预测一次，再用十批新开局检验。平均 Brier 分数从 0.1688 变为 0.1747，五份变准，四份变差。九份改写都在多数批次上胜出，暂时无法判断作者能否识别并拒绝较差的改写。

[阅读研究报告](docs/34-forecast.zh-CN.md) · [比较九份预测](docs/forecast.html) · [逐批记录与复核](experiments/forecast/README.md)

## T31 · 预先写下预测，能让下一份 Skill 更好吗？

供水、峡谷、棱镜三道新题，六份成品均通过离线验收。标准组 G1 比 G0 新增 14 胜、退步 17 局，压力组两者同为 221/300。六轮独立确认中，三轮达到 G1 事先写下的门槛。此次保留原流程。

[阅读研究报告](docs/33-method.zh-CN.md) · [逐局对照](docs/method.html) · [G1 研究 Skill](.agents/skills/test-rgb-hypotheses/SKILL.md) · [六个包与复核](experiments/method/README.md)

## T30 · 首版已经满分，能测出失败反馈的作用吗？

独立作者给出「经纬留色」，三个开发者都从样布反推了可行的供线顺序。生成器保持原样，正式包在 300 个标准开局和 100 个压力开局上都拿到满分，干净安装后另跑 20 局，240 步均能从 RGB 复现。训练没有败局，反馈增益仍无法估计。

[阅读研究报告](docs/32-blind.zh-CN.md) · [离线回放](docs/silk-crossing.html) · [同分的两种走法](docs/silk-comparison.html) · [运行 Skill 与复核](experiments/blind/README.md)

## T29 · 从四条日志发现遗漏的规律

两位独立作者都发现相邻铭牌是否相同能预测旧件风险，各自设计实验并改写检查程序。新样本上，每 540 台平均多检出 35.71、29.39 次故障。

[阅读研究报告](docs/31-discover.zh-CN.md) · [重分开发日志并切换迁移环境](docs/discover.html) · [实验档案与复核](experiments/discover/README.md)

## T28 · 当两种铭牌的含义对调

总体复发概率不变。旧经验让两份程序在对调后首 96 台比此前只见随机铭牌时少查到 3.32、2.85 次故障。最后 96 台，分别有 125、128 组重新达到高低风险分组标准。

[阅读研究报告](docs/30-badges.zh-CN.md) · [对照四种铭牌记录](docs/badges.html) · [实验档案与复核](experiments/badges/README.md)

## T27 · 旧工具还该跳过吗？

每台只有一次检查。旧件复发率从 2% 升到 46% 后，允许自主取证让两份程序在随后 96 台平均多查到 10.63、25.64 次故障。持续低复发时，主动检查有代价。

[阅读研究报告](docs/29-drift.zh-CN.md) · [回放首次不同的实验读数](docs/drift.html) · [实验档案与复核](experiments/drift/README.md)

## T26 · 补回一次检查，谁会被漏掉？

直接换件时，单次补查挽回 107、97 次漏检，又新增 103、97 次漏检。顺延能减轻这一代价，但同一工具隔 20 天复发时，两份程序分别多漏了 99、97 次。

[阅读研究报告](docs/28-makeup.zh-CN.md) · [改变复发比例看补查的代价](docs/makeup.html) · [实验档案与复核](experiments/makeup/README.md)

## T25 · 旧故障刚消失，新故障就来了

设备直接换件时，追查旧工具让 B、C 在接下来的 36 天里平均少报对 4.74、4.43 天。中间有 20 个正常日时，两份程序都保留了撤回收益，换件后的损失消失。

[阅读研究报告](docs/27-handoff.zh-CN.md) · [切换九种间隔看漏检](docs/handoff.html) · [实验档案与复核](experiments/handoff/README.md)

## T24 · 检查日期不变，只换工具会怎样？

发现变化后，优先复查昨天报告的工具，两个程序在每条 120 天的作业流中分别多报对 6.63、6.74 天。新增的正确判断全部来自恢复后及时撤回。

[阅读研究报告](docs/26-followup.zh-CN.md) · [对照四种检查安排](docs/followup.html) · [实验档案与复核](experiments/followup/README.md)

## T23 · 没有告警，什么时候能发现变化？

120 天只有十次复查机会。普通订单没有揭示任何一次变化。自主复查比定期轮换平均多报对 10.15 天和 7.49 天，但两份程序都漏掉了八成短暂变化。

[阅读研究报告](docs/25-patrol.zh-CN.md) · [逐日回放检查与恢复](docs/patrol.html) · [实验档案与复核](experiments/patrol/README.md)

## T22 · 一笔错单能推翻什么？

两位作者都从反例发现工具可有独立计数上限。预算 16 步时，两份程序撤回了错误确信。增加到 60 步后，单件变化的定向成绩各从 204/300 提至 300/300，组合变化和旧设备也全对。

[阅读研究报告](docs/24-rediscovery.zh-CN.md) · [比较两份修订与实验](docs/rediscovery.html) · [实验档案与复核](experiments/rediscovery/README.md)

## T21 · 只改一件工具，确认还可靠吗？

取消共用计数上限后，五种单件变化都让原程序错误确信，原有随机订单仍全部命中。显式加入这些可能后，顺序轮换工具可确认全部七种设置，最坏需要 60 次取件。

[阅读研究报告](docs/23-exception.zh-CN.md) · [自己选择复查顺序](docs/exception.html) · [实验档案与复核](experiments/exception/README.md)

## T20 · 什么时候必须多取两件？

两份程序都能发现八步实验不足。预测十二步订单、总预算相同，允许延长单次实验后，能确定预测的案例从 16/64 升到 64/64。有歧义时，程序会举出能区分两种解释的订单。

[阅读研究报告](docs/22-horizon.zh-CN.md) · [改变预算，查看两种决策](docs/horizon.html) · [实验档案与复核](experiments/horizon/README.md)

## T19 · 当竞争解释成真，程序会改口吗？

让初始作业保留歧义，封顶 3 成为真实规则。两份程序都能用自选实验纠正错误首选，固定实验也能做到。封顶 4 和 5 时，八步实验无法区分，随机评分全对仍会在定向订单上全错。

[阅读研究报告](docs/21-saturation.zh-CN.md) · [自己试八到十二步的实验](docs/saturation.html) · [实验档案与复核](experiments/saturation/README.md)

## T18 · 两种解释都能重放 27 条记录，下一步取什么？

两位作者都设计出了八步实验，能区分两种解释的取件串只占 0.1536%。修订后，两份程序在故障设备和三种相近变化上都全对，原有能力保持。十二步订单拿满分，仍可能漏掉封顶 5 的计数规则。

[阅读研究报告](docs/20-revision.zh-CN.md) · [逐笔比较两版预测](docs/revision.html) · [实验档案与复核](experiments/revision/README.md)

## T17 · 旧规则都被推翻后，程序学到了什么？

两份推理程序封存后，独立出题者给出四种能排除旧库全部 15,558 项的规律。两份程序都在运行中学会其中三种，旧机回归全对。按累计次数排序的设备上，重放记录全对也可能只猜对 4/192 笔新订单。

[阅读研究报告](docs/19-synthesis.zh-CN.md) · [查看假设、证据与实验](docs/synthesis.html) · [实验档案与复核](experiments/synthesis/README.md)

## T16 · 把实验交换给其他设备，会少猜对多少？

保持实验种类和次数相同，按本台记录选实验比打乱分配多猜对 0.98、1.69 个百分点。固定取 32414020 就能分开测试中的十四种真实机制，程序仍可能被更大候选表中的其他解释误导。

[阅读研究报告](docs/18-shuffle.zh-CN.md) · [查看每次交换与读数](docs/shuffle.html) · [实验档案与复核](experiments/shuffle/README.md)

## T15 · 只做一次实验，该取哪几件工具？

去掉编号，每台只给一条作业。面对七种上轮没有出现过的规律，自选实验比等长随机实验的整单命中率分别高 23.77 和 22.18 个百分点。两份程序预先生成的候选表都覆盖了七种变化。

[阅读研究报告](docs/17-unlabeled.zh-CN.md) · [切换实验和设备](docs/unlabeled.html) · [实验档案与复核](experiments/unlabeled/README.md)

## T14 · 八台设备，哪几台需要新解释？

每台随机抽十条作业。两位开发者都正确保留两台正常设备、重新校准两台并为四台提出新解释。16 条自选实验都排除了竞争解释，两人的主预测在实验前就已通过全部七步订单。

[阅读研究报告](docs/16-fleet.zh-CN.md) · [逐台核对预测与反例](docs/fleet.html) · [实验档案与复核](experiments/fleet/README.md)

## T13 · 唯一符合记录的解释也会错吗？

第一批 70 个读数在旧模型中只有一个解。两位开发者分别用自己的取件实验排除全部 14,400 种旧规则，提出和验证依赖上次取件的新解释。最终程序都能用三步识别机型，在两类设备的全部七步订单上预测正确。

[阅读研究报告](docs/15-extension.zh-CN.md) · [自己试取并排除候选](docs/extension.html) · [实验档案与复核](experiments/extension/README.md)

## T12 · 一条旧规则遇到反例，值得从头查吗？

有误记时，两份自主监测程序在 20 天里比一有矛盾就重测多得约 17 分。对照同一程序只读免费日志的表现，允许收费实验分别多得 2.80、2.90 分。两种放回方式同时改变时，实验收益最大。

[阅读研究报告](docs/14-restart.zh-CN.md) · [逐日查看何时重启](docs/restart.html) · [实验档案与复核](experiments/restart/README.md)

## T11 · 程序知道什么时候可以停查吗？

在全部 14,400 种工具柜规则上，两份自主程序都在首次唯一识别时停查，平均取件 9.267 和 9.297 次，全部正确。相同停查条件下，新固定方案平均成本 10.561，有 142 台未识别。

[阅读研究报告](docs/13-stopping.zh-CN.md) · [逐台比较何时停查](docs/stopping.html) · [实验档案与复核](experiments/stopping/README.md)

## T10 · 两次取件就能分开的假设，为什么还要做十次？

随机取件 16 次，99.5% 的方案能区分开发者提出的两个假设。在两人定义的 14,400 种规则中，50.4% 的随机方案能唯一识别工具柜的初始规律。两份自主设计都能做到，分别缩短到两条各五步仍能做到。

[阅读研究报告](docs/12-tapes.zh-CN.md) · [自己设计取件序列](docs/tapes.html) · [随机对照与复算](experiments/tapes/README.md)

## T9 · 实验会改变下一步，程序还会主动去查吗？

两位开发者从自动工具柜的 12 条历史中提出竞争解释，自己设计取件实验、发现变化并改写程序。遇到已见的放回方式，每班分别提高 1.52 和 5.09 分。换成未在试运行出现的放回方式，分别退步 2.96 和 0.74 分。

[阅读研究报告](docs/11-cabinet.zh-CN.md) · [并排查看两个工具柜](docs/cabinet.html) · [实验档案与复算](experiments/cabinet/README.md)

## T8 · 留一次实验防复发，什么时候反而会吃亏？

在每条流至多四次实验的条件下，固定在第 64 步做一次能区分故障的实验。对已经复发的 441 条流，B、C 比自主排期平均多得 1.63、1.70 分。对后来才复发的 71 条流，反而少得 1.07、1.92 分。实际收益同时取决于复发率和复发时机。

[阅读研究报告](docs/10-reserve.zh-CN.md) · [调整复发率与时间分布](docs/reserve.html) · [实验档案与复算](experiments/reserve/README.md)

## T7 · 学会撤销修正后，故障再来怎么办？

两位开发者各看 24 条匿名运行日志，自行判断故障何时会消失。五种情境等权，改写后每 96 步比各自原版多得 0.404 和 0.260 分。单看故障复发后的阶段，两版分别少得 2.303 和 0.572 分。

[阅读研究报告](docs/09-relapse.zh-CN.md) · [逐段对比改写得失](docs/relapse.html) · [实验档案与重跑方法](experiments/relapse/README.md)

## T6 · 故障会自行消失，值得再查一次吗？

在普通验收只有 1/8 的机会回传、设备恢复与持续故障各占一半时，如果要等两次反证才肯回退，定时复查让两份程序分别多得 0.87 和 0.80 分。和保留原程序相比，复查方案没有稳定优势。

[阅读研究报告](docs/08-reversion.zh-CN.md) · [调整恢复比例，查看回本点](docs/reversion.html) · [实验档案与复核方法](experiments/reversion/README.md)

## T5 · 花一件工件做实验，值得吗？

当验收结果只有 1/8 的机会回传时，两份程序都能为自己的生产线选择更有用的实验时机。相比把两条线的查询时刻互换，每 96 步分别多得 0.24 和 0.49 分。计入停产代价后，和完全不查相比，一份少得 0.44 分，另一份多得 0.19 分。

[阅读研究报告](docs/07-query-timing.zh-CN.md) · [比较四种查询排期](docs/query-timing.html) · [程序、原始数据与复算](experiments/timing/README.md)

## T4 · 能发现规律失效，为什么还会越改越错？

两位 Codex 求解者各自从 32 条记录提出假设，指定输入检验，发现分拣规律失效后复查并改写程序。面对试运行见过的变化，两份修订在新工件上的命中率分别提高 24.07 和 12.72 个百分点。换成另一种变化，两份程序都略有退步。

[阅读盲测报告](docs/06-outer-loop.zh-CN.md) · [逐步比较六份程序](docs/outer-loop.html) · [事前约定](experiments/outer/protocol.md) · [预测、代码与运行方法](experiments/outer/README.md)

## 同样记一位，记输赢还是记第 13 件货物？

装架任务有两种来货规则，每局分别有 15 件和 12 件。在四局开发后选程序，记录“有没有看到第 13 件”比只记输赢更能识别刚才的来货规则。开发与评价规则相同时，标准组多赢 40/1,000 局，压力组多赢 24/1,000 局。故意在两阶段之间切换规则，分别少赢 55 局和 20 局。这个信号由研究者设计，尚未验证生成器能否自行发现它。

[转笔函数检查](experiments/pen-policy/) · [装架先验对照](experiments/inductive-bias/) · [六选一复盘](experiments/prior-selection/) · [反馈与分布切换实验](experiments/feedback-bit/)

## A/B/C 配对实验

- **T2**　**[多改写两轮之后，训练反馈还能省下多少步？](docs/04-feedback-comparison.zh-CN.md)**　双摆控制的 A/B/C 配对实验。首版平均用 91.95 步，只看规则改写后用 70.42 步，加入训练反馈后用 64.53 步。[打开本地交互图](docs/feedback-comparison.html)
- **T3**　**[看过落水记录，能多赢几局？](docs/05-failure-feedback.zh-CN.md)**　六对程序从各自的首版出发，各改写两轮。看过败局的程序在标准组净多赢 39 局，压力组少赢 10 局。[逐步对照三版路线](docs/ice-comparison.html)

## T1 · 同一个生成器能否换题

在独立空目录里开发了 [`$learn-observable-task`](.agents/skills/learn-observable-task/SKILL.md)。Codex 根据训练失败写候选，共用脚本固定开局、比较版本、导出策略。完成巡灯后锁定脚本和模板，再接入装架。两题的策略在独立进程中只收 RGB 帧。

| 新任务 | 首版胜局 → 定版胜局 | 由败转胜 / 由胜转败 | 离线对照 |
|---|---:|---:|---|
| 巡灯 · 在 30 步内走完所有灯 | 270/300 → 300/300 | 30 / 0 | [路线分歧](experiments/transfer/beacons/replay.html) |
| 装架 · 按到货顺序填满五个架子 | 28/300 → 167/300 | 148 / 9 | [三个版本的取舍](experiments/transfer/racks/replay.html) |

在另外 500 局装架标准组对照中，避开单格空隙多赢了 165 局。再加入组合估算，救回 130 局、丢掉 73 局，净增 57 胜。[阅读方法、置信区间和失败复盘](docs/research/transfer.zh-CN.md) · [查看进度](STATUS.md)

```sh
python3 -ISB tools/verify_transfer.py --smoke
python3 -ISB .agents/skills/play-beacons/scripts/run.py --task experiments/transfer/beacons/task --episodes 10
python3 -ISB .agents/skills/play-racks/scripts/run.py --task experiments/transfer/racks/task --episodes 10
```

## 原研究的三个发现

| 研究问题 | 实测结果 | 证据 |
|---|---|---|
| 固定标定的机器人程序有多依赖机位？ | 同样的 250 个仿真开局，原机位 250 次成功。平移 5 mm 沿用旧参数仅 36 次，提供正确坐标后恢复到 250 次。 | [1,250 轮配对数据](experiments/camera/trials.csv) |
| 扫雷类任务的目标能统一设成 99% 吗？ | 8×8 的独立规则可解组 1,000/1,000。随机 8 隐患组 952/1,000，随机 12 隐患组 819/1,000。 | [3,000 局记录](signal_results.csv) |
| 根据失败修改程序，在新局面中有用吗？ | 航道拼合新旧策略完成目标的局数从 277/300 提升到 292/300。21 局由败转胜，6 局由胜转败。 | [候选程序和选择记录](research/) |

两款游戏的每一步都由本地程序决定。模型只参与开发与改写。游戏成绩表直接使用玩家可见的状态。另有独立 RGB 工作进程复测，以及可按步核对的离线回放。相机实验仅涉及一个仿真程序，不能用于推断真实机器人成功率，也无法据此判断 JEPA 的有效性。

## 从第一局开始

需要 Python 3.10 或更新版本。游戏与已存结果复核只用标准库。可直接在浏览器里打开仓库副本中的 [信号探测回放](replays/signal/replay.html) 或 [航道拼合回放](replays/drift/replay.html)。GitHub 文件页只展示源码，请下载后打开 HTML。

| 信号探测 · Signal Field | 航道拼合 · Drift Blocks |
|---|---|
| ![数格判断与探测依据](docs/signal-field.png) | ![当前块、预计落点与策略依据](docs/drift-blocks.png) |
| 根据可见数字推断安全格，必要时计算候选位置的风险。 | 枚举可达落点，用消行、空洞、窄谷和高度评估放置方式。 |

在仓库根目录运行。

```sh
python3 -ISB .agents/skills/play-signal-field/scripts/play.py --episodes 10 --seed 3
python3 -ISB .agents/skills/play-drift-blocks/scripts/play.py --episodes 10 --seed 3
```

每批在 `runs/` 下产生独立目录。打开 `replay.html` 查看每步选择和结果。省略 `--seed` 生成新开局。有 Tk 和桌面显示时可以加 `--live`。这两套程序只操作随仓库提供的原创环境。

也可以在 Codex 中打开项目，使用仓库内的 [Skill](.agents/skills/)。

- `$play-signal-field 玩 10 局，保留所有失败和回放。`
- `$play-drift-blocks 连续玩 10 局，每局 80 块，结束后报告分数。`
- `$improve-game-skill 分析航道拼合的失败，比较两个新候选，保留旧版，在新开局上验证。`
- `$play-beacons 使用 experiments/transfer/beacons/task 玩 10 局，保存回放。`
- `$play-racks 使用 experiments/transfer/racks/task 玩 10 局压力组，保留失败。`

## 复算与重跑

```sh
# 核对相机实验记录、两组游戏成绩和 935 个已保存动作
python3 tools/verify.py

# 另在临时目录重跑游戏评测、RGB 检查和落块候选选择，核对结果是否一致
python3 tools/verify.py --full

# 复算巡灯、装架和独立对照。加 --full 重跑 6,680 条新记录并验证导出包
python3 -ISB tools/verify_transfer.py

# 检查候选淘汰、续跑、错误处理、重复开局和文件改动
python3 -ISB experiments/transfer/test_lab.py

# 复核归纳偏置、六选一和反馈切换的记录
python3 -ISB experiments/inductive-bias/run.py
python3 -ISB experiments/prior-selection/select_prior.py
python3 -ISB experiments/feedback-bit/check.py

# 复核 T2 的配对结果和交互图，重跑仿真见 experiments/feedback/README.md
python3 -ISB experiments/feedback/report.py
python3 -ISB experiments/feedback/chart.py --check

# 复核 T3 的胜负和回放，比较第 1 对在地图 15 和 79 上首次分歧时的动作胜算
python3 -ISB experiments/failure/report.py
python3 -ISB experiments/failure/viewer.py --check
python3 -ISB tools/inspect_ice.py 15 79

# 复核 T4 的实验预测、逐流成绩和回放。重跑用 python3 -ISB experiments/outer/run.py rerun
python3 -ISB experiments/outer/score.py
python3 -ISB experiments/outer/viewer.py --check

# 复核 T5 自主实验、追加对照、恢复阶段的净分差和离线回放
python3 -ISB experiments/timing/score.py
python3 -ISB experiments/timing/four.py
python3 -ISB experiments/timing/recovery.py
python3 -ISB experiments/timing/viewer.py --check

# 复核 T6 的配对分叉、回退成本与交互图
python3 -ISB experiments/reversion/score.py
python3 -ISB experiments/reversion/viewer.py --check

# 复核 T7 的改写、复发与故障接替结果
python3 -ISB experiments/relapse/score.py
python3 -ISB experiments/relapse/viewer.py --check

# 复核 T8 的预留额度、查询内容对照与交互图
python3 -ISB experiments/reserve/report.py
python3 -ISB experiments/reserve/viewer.py --check

# 复核 T9 竞争假设、试运行、正式班次分差与逐步回放
python3 -ISB experiments/cabinet/hypotheses.py
python3 -ISB experiments/cabinet/develop.py audit
python3 -ISB experiments/cabinet/score.py
python3 -ISB experiments/cabinet/viewer.py --check

# 重算 T10 的 8,192 组随机对照、短预算结果和交互页
python3 -ISB experiments/tapes/study.py
python3 -ISB experiments/tapes/curves.py
python3 -ISB experiments/tapes/viewer.py --check

# 核对 T11 的候选数量、实验顺序和停查时刻
python3 -ISB experiments/stopping/score.py
python3 -ISB experiments/stopping/viewer.py --check

# 复核 T12 的每日判定、实验费用和回放
python3 -ISB experiments/restart/score.py
python3 -ISB experiments/restart/viewer.py --check

# 核对 T13 的假设、实验分歧、旧模型上界和新旧设备表现
python3 -ISB experiments/extension/score.py
python3 -ISB experiments/extension/viewer.py --check

# 复核 T14 的维护决定、首稿和终稿
python3 -ISB experiments/fleet/score.py
python3 -ISB experiments/fleet/viewer.py --check

# 复核 T15 无编号测试的配对分差与离线回放
python3 -ISB experiments/unlabeled/score.py
python3 -ISB experiments/unlabeled/viewer.py --check

# 复核 T16 的实验分配、整单分差和回放
python3 -ISB experiments/shuffle/score.py
python3 -ISB experiments/shuffle/viewer.py --check

# 核对 T17 的独立出题、假设检验和新订单预测
python3 -ISB experiments/synthesis/score.py
python3 -ISB experiments/synthesis/viewer.py --check

# 复核 T18 的开发实验、盲化修订与配对得失
python3 -ISB experiments/revision/test_revision.py
python3 -ISB experiments/revision/score.py
python3 -ISB experiments/revision/distinguish.py
python3 -ISB experiments/revision/viewer.py --check

# 复核 T19 的配对实验与精确计数
python3 -ISB experiments/saturation/test_saturation.py
python3 -ISB experiments/saturation/score.py
python3 -ISB experiments/saturation/frequency.py
python3 -ISB experiments/saturation/verify_counts.py
python3 -ISB experiments/saturation/viewer.py --check

# 复核 T20 的预算选择与不确定性判断
python3 -ISB experiments/horizon/test_horizon.py
python3 -ISB experiments/horizon/score.py
python3 -ISB experiments/horizon/viewer.py --check

# 复核 T21 的单件变化、候选复查与预算下界
python3 -ISB experiments/exception/test_exception.py
python3 -ISB experiments/exception/score.py
python3 -ISB experiments/exception/frontier.py
python3 -ISB experiments/exception/viewer.py --check

# 复核 T22 的假设发现、修订效果和固定实验对照
python3 -ISB experiments/rediscovery/test_rediscovery.py
python3 -ISB experiments/rediscovery/score.py
python3 -ISB experiments/rediscovery/comparison.py
python3 -ISB experiments/rediscovery/viewer.py --check

# 复核 T23 的自主复查和恢复判断
python3 -ISB experiments/patrol/test_patrol.py
python3 -ISB experiments/patrol/score.py
python3 -ISB experiments/patrol/viewer.py --check

# 复核 T24 的日期与目标对照
python3 -ISB experiments/followup/test_followup.py
python3 -ISB experiments/followup/score.py
python3 -ISB experiments/followup/viewer.py --check

# 复核 T25 的换件间隔和逐日反事实
python3 -ISB experiments/handoff/test_handoff.py
python3 -ISB experiments/handoff/score.py
python3 -ISB experiments/handoff/viewer.py --check

# 复核 T26 的补查、顺延与同件复发
python3 -ISB experiments/makeup/test_makeup.py
python3 -ISB experiments/makeup/score.py
python3 -ISB experiments/makeup/viewer.py --check

# 复核 T27 的主动取证与建议撤回
python3 -ISB experiments/drift/test_drift.py
python3 -ISB experiments/drift/score.py
python3 -ISB experiments/drift/viewer.py --check

# 复核 T28 的分组反转和对照
python3 -ISB experiments/badges/test_badges.py
python3 -ISB experiments/badges/score.py
python3 -ISB experiments/badges/viewer.py --check

# 复核 T29 的假设、追加实验与独立复测
python3 -ISB experiments/discover/test_discover.py
python3 -ISB experiments/discover/score.py
python3 -ISB experiments/discover/viewer.py --check
```

重跑物理仿真需另外取得上游源码并安装 MuJoCo，见[相机实验指南](experiments/camera/README.md)。原始 250 个开局分别在五种设置下运行，统计时应按开局配对。仓库保留本次实验脚本和记录，第三方代码、论文和演示材料通过原始链接引用。

## 进展与下一步

T1 在两个自建任务上复用了相同的评测和打包流程，两题均由同一会话设计和求解。T2 用双摆做了三对开发比较。T3 在随机冰湖上做了六对开发比较，真实败局反馈带来的胜率差在标准组为 +2.17 个百分点，在压力组为 −1.67 个百分点，两组区间都包含零。

T4 从[归纳偏置研究](docs/04-inductive-bias.zh-CN.md)进一步检验了[外层智能](docs/06-outer-loop.zh-CN.md)。T5 将复查机会交给运行中的程序，发现设备恢复正常后仍可能损失大量原有得分。T6 验证了复查时机与回退门槛的作用。T7 让开发者根据可见日志改写程序，发现首次故障时增加的得分可能在复发后丢掉。T8 验证了定向实验的收益随复发时间而变。T9 换到实验会改变柜序的工具柜，验证自主时刻和选点的收益。T10 比较了自主设计与同预算随机取件能排除多少种解释。T11 验证两份程序都能在证据充分时停止校准。T12 验证两份监测程序能在存在误记时选择性重启实验，并在规则恢复后改回。T13 中两位开发者都发现了旧候选范围外的放回规律。T14 检验两位开发者能否从随机日志判断哪些柜子需要新解释，两人均未误改正常设备。T15 验证无编号时自选实验优于随机实验。T16 发现把自选实验打乱后仍保留大部分预测收益。T17 检验独立出题后两份程序能否在运行中归纳旧库之外的规则，发现两者都无法解释按次数排序的柜子。T18 中两位作者从一条错单和可见记录提出竞争假设，用自选实验排除封顶 3，修复推理程序。T19 把封顶 3 设为真实规律，证实两份程序能在获得反证后改掉错误首选，也发现八步实验无法检验更高上限。T20 验证两份程序能自主延长实验，也能在证据不足时给出反例。T21 取消共用上限的前提，发现单件变化可造成错误确信。T22 中两位作者都从错单提出逐件上限，修订程序能主动探查其他工具。T23 验证在普通订单未出现反例时，自主复查仍能发现变化。T24 发现保留检查日、优先追查已报告的工具能减少恢复后的误报。T25 发现故障直接转移时，追查旧工具会挤掉新工具的检出机会。T26 发现补查顺延能改善换件监测，却让同件复发更容易漏检。T27 验证两份程序能通过自主实验发现复发率升高并在回落后撤回建议。T28 验证两份程序能在总体复发概率不变时重新区分两种铭牌的风险。T29 两位作者从日志发现相邻铭牌关系，设计追加实验并修订程序。

按[方向审计](docs/heuristic-learning-lab-audit-2027-01-01.md)暂停工具柜变体。T30 在独立新题上验证了冻结生成器的导出与离线执行。三份首版都没有训练败局，无法估计反馈增益。T31 在三道新题上比较 G0 和 G1，未发现新流程的胜率优势。T32 未观察到追加 130 局能提高预测准确度。T33 在七对评审中加入只重新思考的对照，未发现追加样本的预测优势。T34 在训练胜出的候选中识别出反例率较高的开局，尚未证实主动选样能改善选版。T35 分层加权小幅降低估计误差，机械采用规则与均匀随机仍各误收 6 份。保留 G0 和可选的预测工具。T36 按[当时的任务书](prompts/Codex_Adaptive_Skill.md)在供水上完成一次选型、训练、离线交付。T37 将该流程迁移到独立出的双馆巡签题，与同预算固定纯代码组逐局同分。T38 已在三道新题上分别衡量选型与反馈的增量，所有成品均已离线验收。T39 用纸镇夜灯将假设发现、选择测点和控制胜局分开衡量，完成两批独立开发与离线交付。T40 冻结推断程序，比较动态选点与一次性预排，复算了压力档的最优预排上限。T41 在单台设备上检验异常确认、更新与撤销，保留全部误报和退步。T42 固定证据，比较立即采用、异位验证、局部修改和动态选择。异位验证降低受损率，也会错过正确提案。T43 让程序把一次测量改到新旧表预测不同的位置，发现主动验证能改善控制，也可能妨碍后续诊断。T44 比较首次机会、等待稳定与随机延后，发现恢复更多整表也可能错过控制收益。[T45](docs/47-fieldtests.zh-CN.md) 比较自主发现反例的能力，再检验独立提出的验证条件。保留 T43。Webots 已完成公开复现、独立设题及[区分度预试](docs/50-track-pilot.zh-CN.md)，下一阶段待决策。

[研究任务书](prompts/Codex_Heuristic_Learning_Skill_Lab.md) 中的完整验收仍在进行。重跑固定候选只复核结果。项目尚未验证任意网页或桌面游戏控制、真机执行和完整系统隔离。
