# T45 B · 离线复核

[完整报告](../../../docs/47-fieldtests.zh-CN.md) · [逐台回放](../../../docs/fieldtests.html) · [锁定协议](protocol.md) · [正式运行](formal.log) · [干净目录重放](../clean.log)

```sh
cd experiments/fieldtests/timing
python3 -ISB verify45.py --full
python3 -ISB audit45.py
python3 -ISB release45.py
python3 -ISB viewer45.py
node check-viewer.js
```

使用 Linux x86-64、Python 3.14、libseccomp、Landlock 和 strace。完整重跑会检查每条观测、动作和判定，排除机器计时差异。省略 --full 可复核封存、判分与分支等价性而不启动全部策略进程。离线包入口见 [play-paper-window](../../../.agents/skills/play-paper-window/SKILL.md)，任务路径为 experiments/fieldtests/timing/task。它是实验交付，现用控制仍是 [play-paper-probe](../../../.agents/skills/play-paper-probe/)。

## 档案

- author.json.gz 逐文件保留外部工作目录、入口消息、白名单、资源、材料、原始 Python 调用、拒绝探针、返回值、预测、交付和弃案。按 text 或 base64 解码，time 为 Unix 修改时间，sha 为原始字节摘要。历史轨迹可用 history45.make 从 T43 重建。独立作者通过 19 次入口开发，未拿到正式设备、标签或裁判。开发报告中提到的目录是档案内的 desk。[重算日志](dev-check.log) 记录各开发版本及历史留出的差异。作者原文件包含基础程序，candidate.py 为逐字提取的唯一 fire。P.py 拼接原 V、adapter.py 和此函数。
- seals 按阶段保存时间和输入输出散列。devices、offline-cases、coins 分别是正式设备、验收起始种子、随机带。overlaps.json 是逐批原表交集。协议沿用 T44，正式抽取从 t42.eligible 开始，离线验收从生产族抽，后者没有先减 T39、T40。20 台验收不计新设备收益。hazards 的 probabilities 对应 W，original 对应 T44 原 W（本轮 O）。
- results/情形/策略.json.gz 保存所有动作、轨迹和耗时。alternatives/情形 每 50 台一文件，内容为零起设备索引、机会步、完整重跑结果。scores.json 中 timing 的 options 含每个等待时间与两张表的权重，最后一项为不改测；expected 和 original 是逐台加权结果。summary.json 保留汇总、等待分布、配对、分型、运行时开销和替换结论。delays.counts 最后一项为全程未改测，其他下标是距首次机会的实际步数。
- paired.csv 为复算的 2,400 行实测数据，按情形和从 1 开始的设备编号定位。P_T 为累计分差，P_vs_fixed 为对原表的得分差，P_win28 为末次达标。可按 P_T 小于零、lost_terminal 或 P_harm 查找三种不同的失败。N、E1、E2 在 P/T 上均满分。网页可交互核对另三种情形的每台设备，展示阶段使用事后真值，控制阶段不可见。
- 复算独立作者的开发比较时，在空目录取出 desk 文件，执行 `python3 -ISB recheck.py`。该比较基于历史相容假设，并非正式配对成绩。以下示例只提取程序与历史可见轨迹。

```sh
D=$(mktemp -d)
python3 -ISB - "$D" <<'PY'
import base64,gzip,json,sys
from pathlib import Path
p=json.load(gzip.open("author.json.gz"))
for name in ("base.py","history.gz","common.py","build.py","planner.txt","evaluate.py","candidate.py","recheck.py"):
    v=p["desk/"+name]
    (Path(sys.argv[1])/name).write_bytes(v["text"].encode() if "text" in v else base64.b64decode(v["base64"]))
PY
(cd "$D" && python3 -ISB recheck.py)
```
