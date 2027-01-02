# T46 · 首次动作分歧与反例发现

[研究报告](../../docs/51-divergence.zh-CN.md) · [离线逐步回放](../../docs/divergence.html) · [配对统计](summary.json) · [归档复核日志](clean.log)

两位作者分别设计三色珠工坊 S、五匣分拣台 M。每题两个独立身份各自查找冻结程序的未知失败。B 收到现行开发入口第二节。C 还须明确报告首次动作分歧、此前共同动作和一次局部干预。材料和样本现均公开。请勿把原题或同源变体继续当作未见题。

## 离线使用

从仓库根目录运行，使用 Python 3.10 以上、Linux 和 libseccomp.so.2。只用本地文件。两个实验用 Skill 的使用示例按安装后路径写成，下面命令直接运行归档。换开局可改 seed，压力档追加 `--stress`，输出目录须不存在。

```sh
d=experiments/divergence
out=$(mktemp -d)
python3 -ISB "$d/delivery/S/play-bead-shift/scripts/run.py" --task "$d/tasks/S" --seed 0 --episodes 3 --out "$out/beads"
python3 -ISB "$d/delivery/M/play-shuttle-sort/scripts/run.py" --task "$d/tasks/M" --seed 0 --episodes 3 --out "$out/shuttle"
printf '%s\n' "$out"
```

迁移时复制相应的 [play-bead-shift](delivery/S/play-bead-shift/) 或 [play-shuttle-sort](delivery/M/play-shuttle-sort/) 整个目录，另附 [S](tasks/S/) 或 [M](tasks/M/) 的 task.json 和 judge.py。每步由本地封存代码选择动作。每份成品附带 scripts/check.py，核验清单和损坏拦截。另可重走 [打包决定](decision.md) 所记的发布路径。

```sh
cd experiments/divergence
python3 -ISB delivery.py --new "$(mktemp -d)/kit"
```

## 从归档验证

从仓库根目录进入本目录。需要保留仓库内的 .agents/skills 和相邻的研究目录。本地复算无需重新创建独立角色、联网或启动 Webots。下列步骤保留原账本，不再随机抽样。

```sh
cd experiments/divergence
python3 -ISB test_desk.py
python3 -ISB verify46.py --replay
python3 -ISB intervene.py --replay
python3 -ISB analyze.py
python3 -ISB examples.py
python3 -ISB crosscheck.py
python3 -ISB timeline.py
```

- verify46.py 核对题包和工具摘要、逐次分发材料、历史、虚拟机自报环境、工作时长、交件、重抽输入、计费和匿名材料。重新生成两题预检输入与可达性见证。加 `--replay` 重跑预检、开发和复核，比较 RGB、动作、说明和结果，不要求延迟相等。两种模式都核对交付清单并重放 12 局成品。判因属于人可读的证据，程序仅核对原文、索引和门槛。
- intervene.py 单独核对补充诊断，重放时逐步验证真实建议与实际执行动作。analyze.py 从归档重算分组计数和配对差。examples.py 核对交件中手写的可行方案。crosscheck.py 对复核配对另做可达性检查。timeline.py 从原题裁判重建三条轨迹，核对网页。若已另装 Playwright 和 Chromium，可用对应解释器运行 `python -IB browser.py` 检查两种宽度下的交互。
- 原始角色材料是 gzip 压缩的 JSON。内层每个文件按原文保存。按需查看某个角色的精确交件可用 `gzip -dc developers/M0.json.gz | python3 -c 'import json,sys; print(json.load(sys.stdin)["receipt.json"])'`。工作代码只作为档案阅读，不要在宿主上执行历史脚本。

## 证据顺序

1. [预注册](protocol.md)、[作者任务](author.md)、[预算与门槛](freeze.md)、[分组](allocation.json)、[通用说明](work.md)、[唯一增量](condition.md)。保留 [早期运行器导入错误和修正记录](history/)。[作者档案](authors/)含草稿、自测和未采用代码。[预检](checks/)只用第一份共同成功的样例。策略、裁判、任务契约和开发入口摘要见 [inputs.json](inputs.json)。
2. [角色入口](desk.py) 每次用 [一次性客体](../track-design/vm/) 运行。外层平台权限与历史不可独立证明，故仅作公开探索。开发时 [lab.py](lab.py) 记账和分发，按身份保存 [原始开发交件](developers/)。导出的 Markdown 去除行末空格，完整主张、预测与失败轨迹在同名压缩档案。guest 只返回前 14,000 字符脚本输出，批次结果另存。
3. [后抽样记录](confirmations/draw.json)、[原对与新增对](confirmations/inputs.json)、[判定](gates.json)、[匿名审阅](review/) 和 [后置来源排除](exclusions.json)。单局文件如 M0-1-0-ab0.json 依次标识开发者、交件序号、配对号、a 对照或 b 变例、b 基线或 r 见证及冷启动编号。配对 0 是原对，1 至 3 是新对。评审只看题面、策略、去身份的解释和替代解释、每对场景及第一份一致回放和判定，原始轨迹全部保留。
4. [可达性定义](diagnostic.md)、[结果与完整成功路径](reach.json)、[补充探索设计](counterfactual.md)、[单动作替换](interventions.json)。interventions 中每一文件名依次标识身份、尝试号、替换步和执行动作。每步记录图像、原程序建议、说明和实际执行动作。诊断步号与参数下标均从 0 起。
5. 更新实验要另开题包和目录。勿在原目录调用创建、抽样或写入模式覆盖结果。任务实现、程序派生物、预检输入、开发触发与复核输入均属已知。
