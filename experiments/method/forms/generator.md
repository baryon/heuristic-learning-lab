---
name: learn-observable-task
description: 为可信的本地 RGB 任务从零编写候选程序，根据训练失败改写，在配对开局中评测并导出独立的 Python 求解 Skill。
---

# 从可见反馈生成策略

例如“用 $learn-observable-task 研究任务目录 T，最多两轮，把结果保存在 S，导出到 O”。本会话编写候选代码，脚本管理证据、选择和打包。不要调用嵌套智能体或付费服务。需要 Python 3.10+，仅使用标准库。Linux 安装 libseccomp.so.2 时工作进程启用系统调用过滤，其他环境仅有 Python 审计。只用可信的本地代码。

## 接口

任务目录须有 task.json（小写短横线 id、title、legend、width、height、limit、供开发者阅读的 rules）和独立的 judge.py。公开规则应足以编写策略。裁判在父进程加载，不能作为策略库。裁判提供 make(seed, variant)，variant 为 standard 或 stress。实例提供唯一的实际布局或序列字符串 case_id、image() 返回行优先 RGB24 bytes、step(action) 接受 JSON 动作、status 为 playing、won 或 lost、score 为整数。非法动作引发 ValueError。开局需可操作，终局应在 limit 内。任务要能按种子重建，并有足够不同开局供去重。

每个候选是单个 .py 文件，提供 decide(rgb) 返回二元组（动作，简短说明文本）。逐局新进程，允许局内记忆。可用内建功能和已预载的 collections、functools、itertools、math、json 模块。不得访问外部数据、未来帧、种子、文件、网络或模型，不得主动打印。每次应答 2 秒内，JSON 行小于 8192 字节。异常、超时和非法动作均计零分败局。

## 执行

将 L 设为本技能目录的 scripts/lab.py。S 是新实验目录，T 是任务目录，O 是以 play-<任务 id> 命名的新目录。遵循用户预算。默认训练 100，逐轮确认 30，验证 100，最终 300，压力 100，最多两轮。只在 prepare 前调整。先写下研究问题、评分约定和停止理由。仅据公开规则在实验目录外分别写简单合法基线和首版，不要读现成解法。

1. `python3 -ISB "$L" prepare "$S" "$T" base.py v0.py --rounds 2` 固定任务、程序、公共代码和预算。可用 --train、--confirm、--validation、--test、--stress 指定样本数。
2. `python3 -ISB "$L" train "$S"`。只看 results/train.*.csv 的训练反馈，用 `python3 -ISB "$L" replay "$S" runs/example --versions v0 --indices 0` 重建一局，行号从 0 计。查看 frames.json 或 replay.html。新一轮从当前晋级者的真实薄弱点出发。
3. 先 `python3 -ISB "$L" propose "$S" "训练案例、原因、预计改善及反例"`，再编写新文件 candidate.py，运行 `python3 -ISB "$L" compare "$S" candidate.py`。每轮仅一个新候选，训练和本轮确认均按胜局数、总分依次严格胜出才能晋级。只用训练反馈决定下轮改法。保留失败版本。按预定条件停止，否则重复本步。
4. `python3 -ISB "$L" finish "$S" "$O"` 在独立验证集从晋级者与首版中择优，平局选首版。导出原字节后抽取新开局比较三版，写 summary.json 和 archive.json。结束前不得查看测试与压力组。勿用测试结果修改本次程序。
5. `python3 -ISB "$L" verify "$S"` 核验归档并复算，添加 --rerun 逐局核对轨迹。用 `python3 -ISB "$O/scripts/run.py" --task "$T" --episodes 10` 独立运行。报告配对得失、失败、限制和证据位置。只重跑已有版本不算新学习。

单写入者。中断后先看 plan.json、proposal-N.json、decision-N.json 和 freeze.json；已完成步骤无需重做。重复未完成的 train、compare 或 finish，沿用同一源码、参数、目录和开局。摘要冲突、任务无法提供足够开局或新研究需要改预算时另开目录，保留旧数据。
