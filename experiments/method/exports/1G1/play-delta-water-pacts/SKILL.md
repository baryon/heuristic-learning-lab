---
name: play-delta-water-pacts
description: 在随附的本地「三角洲供水公约」任务上运行冻结 RGB 策略，批量游玩并保存离线回放。
---

# 三角洲供水公约

用户可说“用 $play-delta-water-pacts 连续玩 10 局，保存回放”。需要 Python 3.10+ 和对应的可信任务目录。
用一次命令启动整批，策略逐步看 RGB 决策。禁止在局内接管或改策略。

```sh
python3 -ISB <本技能目录>/scripts/run.py --task <任务目录> --episodes 10 --seed 3
```

省略种子则随机抽样，`--stress` 进入压力组，`--out` 指定新目录。默认写入 runs/。
读取 episodes.json 和 replay.html 报告胜负与异常。摘要不符时停止，检查 manifest.json。
只支持此版本的本地任务。若缺少任务目录，先定位包含匹配 task.json 和 judge.py 的目录。
