# T31 · 三道新题，两种改写流程

[研究报告](../../docs/33-method.zh-CN.md) · [配对回放](../../docs/method.html) · [事前方案](protocol.md) · [汇总数据](summary.json) · [G1 操作说明](../../.agents/skills/test-rgb-hypotheses/SKILL.md)

## 使用导出的 Skill

下列命令都从仓库根目录执行。导出的每个目录都可单独复制。只需完整的 play 包和同题的 task.json、judge.py。程序和裁判按摘要匹配。运行结束后打开输出目录内的 replay.html，逐步耗时及终局在 episodes.json。输出路径要用新目录，省略 --out 会生成随机目录。

| 任务 | 原流程 G0 | 反例与预测 G1 | 题面 |
|---|---|---|---|
| 三角洲供水公约 | [1G0](exports/1G0/play-delta-water-pacts/) | [1G1](exports/1G1/play-delta-water-pacts/) | [规则](tasks/1/task.json) |
| 峡谷翼航 | [2G0](exports/2G0/play-canyon-wing/) | [2G1](exports/2G1/play-canyon-wing/) | [规则](tasks/2/task.json) |
| 棱镜合光 | [3G0](exports/3G0/play-prism-crosslight/) | [3G1](exports/3G1/play-prism-crosslight/) | [规则](tasks/3/task.json) |

```sh
base=experiments/method
python3 -ISB "$base/exports/1G1/play-delta-water-pacts/scripts/run.py" --task "$base/tasks/1" --seed 31500 --episodes 10
python3 -ISB "$base/exports/2G0/play-canyon-wing/scripts/run.py" --task "$base/tasks/2" --seed 31500 --episodes 10 --stress
python3 -ISB "$base/exports/3G1/play-prism-crosslight/scripts/run.py" --task "$base/tasks/3" --seed 31500 --episodes 10
```

同题两个包的 Skill 名称相同，需要让宿主发现时，把其中一个完整的 play 目录放入空项目的 `.agents/skills/`。各包单独测试，仓库没有把这六个包同时安装成默认策略。只运行可信的本地程序。普通命令不包含额外的父进程隔离。

## 复核

使用 Python 3.14.4 和标准库测试过。复核调用已写好的策略，无需模型。默认分析会校验版本链、文件、提案、样例、选版、配对及阈值，并重建发给作者的训练画面。全量模式另按原种子复跑每一条评测，包含两个流程未选中的改写。会并行启动六项研究，单步时限仍为两秒。

```sh
python3 -ISB experiments/method/test_method.py -v
python3 -ISB experiments/method/analyze.py
python3 -ISB experiments/method/analyze.py --full
python3 -ISB experiments/method/reader.py --check
python3 -ISB experiments/method/check_offline.py --host
```

最后一条另需 Linux x86-64、系统 /usr/bin/python3、libseccomp.so.2、Landlock ABI 至少 3、/usr/bin/strace 及跟踪自己启动的进程的权限。无 Codex CLI 时去掉 --host，仅复核独立批量执行。沿用 T30 [隔离启动器](../blind/guard.py)和[宿主扫描](../blind/scan.py)。运行中复制包和匹配的两份任务文件，清空环境、关闭输入、限制文件和网络访问。核对运行器和工作进程树、RGB 重放、导出前后轨迹、动作说明与终局。进程追踪原文在临时目录核对，保留聚合计数。宿主只发发现请求，没有发起模型对话。

## 查看改写证据

- [lock.json](lock.json) 记录六个 G0 文件、三个 G1 文件、作者说明、任务领域及预算。按[各角色说明](forms/)分发，独立上下文只读自己的临时目录。[主持脚本](run_study.py)负责封存、分发、抽样和批量运行。不要在归档上新抽样或重新选版。
- [records/](records/) 的 1、2、3 是共用基线和首版。其余目录按任务和方法命名，子目录 1、2 代表改写轮次。brief.json 列出父版和训练行，frames.json 中每步为 RGB24 的 base64、动作和说明。G0 写 proposal.md，G1 写 forecast.json。每轮保留候选、补丁、改动说明、训练复核与作者复盘。v1、v2 目录若存在，记录该版本未被选中时的追加留出测试。
- [receipts/](receipts/) 记录本机收件时间和文件摘要。仅凭这些材料无法复现作者写代码的模型采样或证明开发时只看过授权材料。[调度纠正](incident/README.md)保留峡谷首次确认时多抽但未使用的开局。
- [studies/](studies/) 是原 G0 格式，cases 含隐藏开局，results 含逐局结果与计时。归档在选版后公开。decision-N.json 按训练和确认选父版，freeze.json 按验证集选成品。[offline/](offline/) 是六份干净安装的原始回放和运行证据。
- [汇总](summary.json)的 studies 含两轮改写、G1 预测核对、晋级和成本。test、stress 分别汇总标准与压力。G0、G1 单独出现表示成品，后缀 .v1、.v2 指实际候选。A 是共同首版。配对按左减右，gain 为新增，regression 为退步，score 是总分差。胜率差与均分差对三题等权，区间每题内按共同开局重抽。轨迹摘要含说明文字。
- 回放页从已有开局逐题重建四类首例，新增胜局、退步、同胜负不同分、同分不同轨迹。无上述差异展示首局。原始像素与程序说明都来自封存程序。`reader.py` 不加 --check 可重新生成页面。
