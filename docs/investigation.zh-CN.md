# 几千字节的程序能复现什么？

**机器人挑战研究档案 · 截至 2026 年 12 月 31 日**

在同一批 250 个仿真开局中，一套 4,335 字节的控制程序原先全部通过。把俯视相机平移 5 毫米、继续使用旧标定，通过数降到 36。保持新机位、把已知的正确坐标告诉程序，250 个开局又全部通过。**重新标定这一项干预，就改变了对同一套程序能力的判断。**

这项独立实验只涉及一份公开提交。以下先追溯原始声明，再核对不同提交用什么输入、执行什么动作、按什么条件评分，最后说明为什么要做这组配对测试。

[五页研究报告](JEPA_5KB_Research_2026-12-31.pdf) · [复测目录](../experiments/camera/) · [汇总数据](../experiments/camera/summary.csv) · [逐次记录](../experiments/camera/paired.jsonl)

## 从真机演示到代码挑战

| 日期 | 公开材料 | 可核实的内容 |
|---|---|---|
| 12 月 13 日 | [孙俊涵的声明](https://x.com/DavidSunok47/status/2132123317746499813) | 作者称已解决 JEPA，预告开源。 |
| 12 月 23 日 | [发布帖](https://x.com/DavidSunok47/status/2135715950850867289)与 [INTACT-Zero 项目页](https://roboparty.github.io/INTACT-Zero/) | 公开了从仿真迁移到真实机械臂的演示。发布帖没有明确说明这就是 13 日承诺的全部成果。 |
| 12 月 24 日 | 翁家翌的 [Beating Neural Nets with Code](https://trinkle23897.github.io/beating-neural-nets/) 与[实验仓库](https://github.com/Trinkle23897/beating-neural-nets) | 将直接根据反馈修改策略代码的开发方法称为 Heuristic Learning。 |
| 12 月 29 日 | [挑战说明](https://x.com/Trinkle23897/status/2137792253796175998) | 尝试用约 5 KB 的程序完成类似的四项操作及一次干扰恢复，不使用示教轨迹训练策略。 |
| 12 月 30 日 | [六份提交的汇总](https://x.com/Trinkle23897/status/2138156935421755597)与[补录三份提交](https://x.com/Trinkle23897/status/2138187184964256041) | 翁家翌说明，补录成绩来自 Codex 根据公开代码和视频自建的仿真复测。 |

据[团队的中文说明](https://lab.roboparty.com/zh/projects/intact-zero)，约 1,800 万参数的策略从零训练，每项任务使用 500 至 1,000 条仿真轨迹，部署前没有真机数据微调。6 分 42 秒的连续录像展示同一套联合训练策略在双臂 PiPER 上转动魔方一面、竖直插笔、排列 J、E、P、A 字母块。耳机入盒并合盖使用 Luna V3。另有操作者移动积木后机械臂继续追踪的片段。

把这些视频与参赛程序放在一起看，需要注意三个区别。

- **硬件与分母。** 当时核对的[官方仓库快照](https://github.com/Roboparty/INTACT-Zero/tree/d592ca1ab01f3c72c85cf135fb546392b3636644)主要是展示网站和媒体文件。未见足以重建训练、推理和评分的完整材料。仅凭录像无法确定真机测试的全部尝试次数。
- **任务与动作。** 转动一层和完整复原魔方的要求不同。即便都叫耳机入盒，各项目在耳机数量、是否合盖、机械臂及夹具上也有差异。
- **两类扰动。** 汇总帖中的附加扰动是改变物体初始位置。第五项任务则在运动途中推移物体。前者检查新开局适应能力，后者还要求观察变化并纠正动作。

## 九份提交的证据边界

下表按首帖及补录的顺序列出当时的策略字节数。自测由提交者在各自环境中完成，翁复测指挑战组织者公开的成绩。本项目对其中一套另外做了相机实验。部分项目链接指向会继续更新的主分支，不能假设今天的文件与首帖版本一致。

| 提交者与资料 | 字节 | 输入、评分和版本差异 |
|---|---:|---|
| [brianmuen](https://github.com/brian-muen/2265/blob/main/benchmark/README.md) | 2,265 | 三路 RGB，无任务名。自测冻结后确认集 [3,498/3,500](https://github.com/brian-muen/2265/blob/main/benchmark/results/confirm.json)。压缩解包后为 4,050 字节 Python。 |
| [zhao_vector](https://github.com/HaochenZhao/myjepa/tree/e95d4ab2b841a7b1eec80c48d42be0c1657407fc) | 4,335 | 任务指令、RGB、已知相机参数和颜色标记。作者[独立测试](https://github.com/HaochenZhao/myjepa/blob/e95d4ab2b841a7b1eec80c48d42be0c1657407fc/reports/rgb/rgb-test-1798549088498491896/summary.json)通过 24,980/25,000。 |
| [lonietzzz](https://github.com/ziangit/5kb-robot#results) | 4,948 | 单路 RGB，无任务名。自测 5,998/6,000，按接近和下降两个时点分别测试推移恢复，因此有六组条件。 |
| [jiufeng0924](https://github.com/CoreSheep/trinkle) | 6,287 | 五项挑战任务自测各 100 次常规、20 次偏移，合计 600/600。七项总分还包含转笔和打砖块，不用来表示这五项。详见[复现说明](https://github.com/CoreSheep/trinkle/blob/main/REPRODUCE.md)。 |
| [GaoYipeng](https://gaoypeng.github.io/code-solve-jepa/) | 4,918 | 合成俯视 RGB 与模拟夹爪。作者自测 499/500，唯一失误是盒盖角度超过限值。翁复测的耳机任务常规为 96.67%，附加扰动为 96%。 |
| [JiarenCai](https://github.com/copula-lab/intact-zero-hl) | 5,099 | 策略读取仿真位姿与目标。早期版本在翁复测的魔方扰动组中为 0%，后续修订为 5,081 字节。 |
| [cheng_zhenglin](https://x.com/cheng_zhenglin/status/2137841881212150237) | 999 | 点云聚类，依赖数值和聚类库。翁复测常规 100%、扰动 99.8%。 |
| [Evan_THU](https://github.com/LinghaoChan/code2jepa/blob/main/code2jepa.py) | 3,517 | 接收任务名、物体坐标等数值观测。翁复测两组均为 100%。 |
| [ZenghaoTang](https://x.com/ZenghaoTang/status/2137949095679443322) | 4,868 | 作者自测 998/1,000，翁另行复测两组均为 100%。 |

**字节数衡量的是各项目划定范围内的程序体积。** 例如，myjepa 计入规划、视觉估计和标定常数，另有 NumPy、渲染、逆运动学和伺服控制。Brian 在[原帖讨论](https://x.com/brianmuen/status/2137909978983747622)中自估开发消耗约 2.5 亿 token，未见完整账单或统一计量口径。要估算部署收益，至少要分别列出开发成本、运行依赖、执行延迟和异常维护成本。

## 三个值得追查的反例

### 只改画面，如何知道控制器真的在看？

在 [5kb-robot 的目标调换实验](https://github.com/ziangit/5kb-robot/blob/main/targets/results/swap.csv)中，研究者保持物理场景不动，只改变输入画面中的目标位置。插笔从 100/100 变为 0/100，耳机从 100/100 变为 1/100。目标像素确实影响了动作。但根据[开发记录](https://github.com/ziangit/5kb-robot/blob/main/docs/method.md)，这两项都只取首帧，使用已知桌面尺寸与镜头内参，从桌边拟合相机位置。这个对照能证明视觉输入有用，不能证明程序会在运动途中持续纠错。

### 魔方移动后，为什么只改抓取点还不够？

[Copula Lab 的同起点对照](https://github.com/copula-lab/intact-zero-hl#what-changed-when-we-moved-the-cube)保持支架和目标固定，将魔方沿随机水平方向再移动 5 毫米。200 个开发开局中，固定点抓取通过 33 次，按测得位置抓取后原地转动仅过 1 次，抓住后向支架中心移一半再转动则过了 200 次。转动时与释放后各有 4 毫米容差，折半调整将两端的名义偏差都控制到约 2.5 毫米。新版另抽常规、偏移各 500 次，作者报告魔方两组均全过。开发集、作者新测与翁的旧版复测是三份独立记录。

### 单项改动退步，组合能否进步？

[字母初始排列实验](https://github.com/ZhiyaoWen999/intact-zero-5kb/blob/master/ARMS.md)固定字母朝向，对 16 组槽位分别测试 24 种排列。4,805 字节版固定分工通过 89/384。只依据抓点选臂降到 46/384，只让放下物体的手臂撤回升至 156/384，两者组合达到 378/384。手臂能否够到物体与另一只手是否挡路相互影响。程序搜索若每次仅保留单独增分的改动，就可能遗漏有效组合。

## 独立复测：相机偏移会带来多大影响？

选择 myjepa 是因为它公开了[原始配置](https://github.com/HaochenZhao/myjepa/blob/e95d4ab2b841a7b1eec80c48d42be0c1657407fc/reports/rgb/rgb-test-1798549088498491896/config.json)、[采样器](https://github.com/HaochenZhao/myjepa/blob/e95d4ab2b841a7b1eec80c48d42be0c1657407fc/jointed/layout.py)和[判分程序](https://github.com/HaochenZhao/myjepa/blob/e95d4ab2b841a7b1eec80c48d42be0c1657407fc/jointed/sim.py)，而且可以单独改变渲染相机和策略各自使用的位置坐标。作者明确写出了固定标定的假设，以下测试主动改变了这项假设。

1. 核对 [22 份文件的摘要和运行环境](../experiments/camera/paired_plan.json)。使用 Linux、Python 3.13.5、MuJoCo 4.2.0、NumPy 2.6.0。单独回放[上游五个首例](../experiments/camera/reference_first.jsonl)，均通过，未并入新抽样。
2. 使用挑战原帖编号 `2138156935421755597` 为根种子，经上游公式为五项任务各生成 50 个开局。每个开局执行五次。物体初态、物理参数、评分器、焦距、高度和腕部相机均保持不变。
3. [配对脚本](../experiments/camera/camera_test.py)只调整两个量。渲染端的 `camera.Y` 表示实际机位，坐标换算端的 `vision.Y` 表示策略采用的机位。原始 Y 坐标为 −55 毫米，下表列出相对偏移量。

| 实际偏移 | 策略修正 | 排字 | 转魔方一层 | 插笔 | 耳机 | 推移后排字 | 合计 | 通过率 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 mm | 0 mm | 50 | 50 | 50 | 50 | 50 | 250/250 | 100% |
| +2 mm | 0 mm | 50 | 50 | 18 | 25 | 50 | 193/250 | 77.2% |
| +5 mm | 0 mm | 0 | 35 | 0 | 1 | 0 | 36/250 | 14.4% |
| −5 mm | 0 mm | 0 | 35 | 0 | 0 | 0 | 35/250 | 14.0% |
| +5 mm | +5 mm | 50 | 50 | 50 | 50 | 50 | 250/250 | 100% |

每个任务格的分母为 50。最后一行由实验者提供正确坐标，未增加学习步骤。正向平移 5 毫米后，单独纠正换算参数便使 214 个失败开局重新通过。程序没有自己发现相机移动。

**从一条记录复查。** 在[逐次表格](../experiments/camera/trials.csv)筛选 `task=marker`、`case=0`。原始机位的判定窗口最大位置误差为 0.507 毫米。平移 +5 毫米仍用旧标定时，误差达到 104.862 毫米，同时出现位置和朝向错误。按正确坐标换算后，误差回到 0.523 毫米。[原始日志](../experiments/camera/paired.jsonl)中的图像请求记录显示该项只有开局俯视图。最终误差可能远超相机偏移量，单凭终局标签无法确定中间哪个接触动作首次失败。

**适用范围。** 上游判定的位置容差为插笔与耳机各 2 毫米、字母 6 毫米、魔方 8 毫米。不同操作的夹持、朝向和释放条件也不同。实验没有换机械臂、外观、镜头方向或光照，也没有测试另外八份提交或真实硬件。1,250 次运行共享 250 个初态。即使某任务在一项条件下 50 次全过，按独立同分布抽样计算，双侧 95% 精确二项区间下界也只有约 92.9%。不能据此独立确认 99% 的总体通过率。

## 这项调查给后续实验留下了什么

[Code as Policies](https://arxiv.org/abs/2209.07753) 在 2022 年展示了大模型生成调用感知与控制接口的程序。[AlphaEvolve](https://deepmind.google/blog/alphaevolve-a-gemini-powered-coding-agent-for-designing-advanced-algorithms/) 探索了如何用自动评分筛选代码改动。[ACE-CaP-0 预印本](https://arxiv.org/html/2611.16872v1)则允许开发时请求机器人示范、使用仿真并获取真机反馈。作者在八项任务上冻结程序后，每项执行 30 次，合计 221/240。这个真机结果支持进一步研究代码策略，但任务与机器人挑战不同，无法直接比较成绩。

[I-JEPA](https://arxiv.org/abs/2301.08243) 研究如何从上下文预测目标表征，[V-JEPA 2](https://ai.meta.com/blog/v-jepa-2-world-model-benchmarks/)进一步研究视频、预测和规划。把四个字母摆到指定位置只检验操作结果。要判断表征预测本身的贡献，需要在相同数据、机器人、传感器、控制频率和评分规则下，对照加入与移除相应预测目标的版本，并加入一个有竞争力的传统控制程序。

对可执行 Skill，最有价值的后续问题是**它如何知道自己的适用条件仍然成立**。在网格游戏中，可以逐项改变画面缩放、配色或棋盘尺寸，检验程序何时需要重新识别输入。先固定评分器，保留失败现场，分别测试固定程序、增加输入检查的程序、收到开发反馈后重新生成的程序。已有失败局用于定位问题，新抽取的局面用于判断新版本是否值得发布。上面的相机实验验证了条件变化对冻结策略的影响，尚未检验智能体能否自行诊断和修复该变化。
