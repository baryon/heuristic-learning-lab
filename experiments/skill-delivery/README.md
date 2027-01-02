# 执行 Skill 的交付检查

[外层入口](../../.agents/skills/develop-executable-skill/SKILL.md) · [交付脚本](../../.agents/skills/develop-executable-skill/scripts/release.py) · [可运行测试](verify.py) · [设计说明](../../docs/executable-skills.zh-CN.md)

## 怎样检查三种运行方式？

从可信仓库根目录运行，使用 Python 3.10 或以上和标准库。第一条自动清理临时目录。需要保留程序、收据和回放时用第二条，目标必须是新目录。

```sh
python3 -ISB experiments/skill-delivery/verify.py
python3 -ISB experiments/skill-delivery/verify.py --out runs/delivery-example
```

第二条会生成三个程序。退出测试后，可只带模型程序和配套的示例任务到其他目录运行。

```sh
D=runs/delivery-example
python3 -ISB "$D/model/play-sensor/scripts/check.py"
python3 -ISB "$D/model/play-sensor/scripts/run.py" --task "$D/task" --episodes 3 --seed 0
```

| 执行方式 | 验收对象 | 学习参数 | 导出前后行为相同 | 标准与压力胜局 |
| --- | --- | ---: | ---: | --- |
| `code` | [双馆巡签](../../.agents/skills/play-twin-halls/) | 0 | 6/6 | 3/3、1/3 |
| `hybrid` | [三角洲供水公约](../../.agents/skills/play-delta-water-pacts/) | 1,408 | 6/6 | 2/3、0/3 |
| `model` | 临时双色读数任务 | 6 | 6/6 | 3/3、3/3 |

2027-01-02，日本时间。Linux、Python 3.12、策略进程采用 seccomp。每组使用公开种子 0、1、2。前两份导出包的注册文件及 manifest 与原件逐字节相同。第三份由测试程序用四条带标签的颜色样本拟合两个 RGB 质心，策略选择最近的质心。该小例子只检验模型参数能否随成品迁移。没有安排全新题目的独立学习比较。

检查通过也允许输局。供水压力组的三局都输了，源程序和导出程序在相同输入上做出了相同选择。这个结果证明导出保留了版本行为，不能当成任务达标或选型更好的证据。

## 如何交付实际选中的候选？

以下命令使用已选定的供水版本复演一次交付。实际研究换为选版时封存的摘要、代码、版本与任务。选版后保存摘要，不要以交付时重新计算的值冒充此前封存结果。

```sh
python3 -ISB .agents/skills/develop-executable-skill/scripts/release.py \
  --task experiments/method/tasks/1 \
  --policy .agents/skills/play-delta-water-pacts/scripts/policy.py \
  --version v0 --route hybrid --weights COEFFICIENTS \
  --expected 55adaf4828d3bf9f0ae046e4c6dba59f0a71602c907e9a92fce89678d36fffe0 \
  --out runs/water-delivery
```

1. `release.py` 复用固定的 [bundle.py](../../.agents/skills/build-adaptive-rgb/scripts/bundle.py)。默认最多 8,192 个学习参数、524,288 字节。使用 `--max-parameters` 和 `--max-bytes` 传入事先声明的限额。脚本不能判定某个数值是否由学习获得，开发者须提供训练记录。
2. 标准和压力各复制一份新包。临时目录只放成品与必需的 `task.json`、`judge.py`。在新进程中核验完整性，执行相同种子的程序，再与原策略对照。比较场景、状态、得分、步数、运行模式及整段画面、动作和说明的摘要。耗时保留但不要求一致。
3. 输出目录中只有 `play-<id>/` 供安装。另行提供匹配的环境。若输入任务使用绝对路径或含空格等字符，打包示例写成通用的 `task`，运行时用 `--task` 指向真实位置。训练器、历史数据和开发助手不放入运行包。
4. `evidence/receipt.json` 记录版本、任务、策略、模型大小和两档一致性。各档另存 `episodes.json` 和 `replay.html`。可用 `--aux-report` 记录开发辅助预测器报告的摘要，研究目录另存报告原文。这个字段是开发者声明，脚本无法据此证明预测器有效。
5. 验收失败不会交付半成品。测试还覆盖禁止复写、未声明权重、参数超额、封存后改动与非法动作。发布前另做独立盲评、成本测试和回归。此检查使用同一套运行器，不替代独立裁判或系统级隔离测试。

## 可以脱离本仓库吗？

执行层可以。复制生成的 `play-<id>` 和匹配的本地可信任务包，安装所需 Python 环境即可运行。研究层目前依赖同级的 `build-adaptive-rgb` 和 `learn-observable-task` 工具，保留本仓库布局最方便。真实桌面、网页或机器人的控制还需要对应的输入与动作适配器。
