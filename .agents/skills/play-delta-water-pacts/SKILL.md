---
name: play-delta-water-pacts
description: "用冻结的规则与本地小模型混合策略离线运行「三角洲供水公约」，支持标准与压力开局、连续游玩、保存回放和报告成绩。"
---

# 三角洲供水公约

运行已封存的规则与本地小模型混合策略。用户可以指定局数、压力组和输出目录。默认批量执行 10 局。只启动本地程序，不在局内代替策略做决定。运行失败时报告错误。

从项目根目录执行，迁移安装后将路径改为该技能和所匹配的独立任务包目录。任务包单独提供 task.json 与 judge.py，运行前自动核对两个文件的摘要。需要 Python 3.10 以上，隔离验收使用 Linux 和 libseccomp.so.2。

```sh
python3 -ISB .agents/skills/play-delta-water-pacts/scripts/run.py --task experiments/method/tasks/1 --episodes 10
```

压力组追加 `--stress`，使用 `--seed` 复现开局，`--out` 指定尚不存在的目录。读取输出中的 episodes.json 核对胜负、得分和错误，打开 replay.html 查看完整动作与画面。默认输出到 runs 下的新目录。

先运行技能内的 scripts/check.py 可以自检并验证损坏拦截。manifest.json 登记代码、依赖的任务摘要和参数。学习参数如有均随策略源码封存，无需另装训练环境，禁止调用大模型或在运行时修改权重。
