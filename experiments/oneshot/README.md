# T48 · 只允许一次干预，选哪一步？

[研究报告](../../docs/53-oneshot.zh-CN.md) · [逐步回放](../../docs/oneshot.html) · [完整计数](stats.json) · [复核日志](clean.log) · [外层方法与下一步](transfer.md)

## 独立运行三道题

每个 ZIP 都带隐藏的 .agents 目录、任务包、说明和启动程序。分别解压，在各自目录运行。无需研究仓库、联网、模型服务或再训练。脚本要求 Python 3.10 以上，验收环境为 Linux、Python 3.14、libseccomp.so.2。

| 题目与实验版 | 每一步的决策方法 | 标准档胜局 | 压力档胜局 |
| --- | --- | ---: | ---: |
| [潮窗联算](tasks/P/rules.md) · [ZIP](offline/play-tidal-windows.zip) | [记忆化求最短批次](tasks/P/reference.py) | 2/3 | 1/3 |
| [山顶站的五座升降笼](tasks/Q/rules.md) · [ZIP](offline/play-summit-lift.zip) | [动态规划求可送走的最多人数](tasks/Q/reference.py) | 1/3 | 1/3 |
| [温室里的七天](tasks/W/rules.md) · [ZIP](offline/play-greenhouse-canal.zip) | [水量下界剪枝与深度优先搜索](tasks/W/reference.py) | 1/3 | 2/3 |

```sh
python3 -ISB run.py --episodes 3 --seed 0 --out demo
python3 -ISB run.py --episodes 3 --seed 0 --stress --out stress-demo
```

每次用新的输出目录。打开其中的 replay.html 逐帧查看，episodes.json 记录终局。18 个公开验收开局只有 8 个存在成功路径。其余 10 个无解，失败均按原样保留。源码与交付包 18 局配对一致。可查[压缩包摘要与逐局可解性](offline/index.json)、[交付收据和原始回放](delivery/)。三份内层 Skill 使用抽样前锁定的参考程序，策略只读当前 RGB。其胜负独立于一次干预实验。任务有完整短时域规则，因此选择纯代码。没有衡量其他路线的相对优势。

## 在完整仓库复核

保留 .agents/skills 与相邻实验目录。在仓库根目录按下列顺序执行，已有记录只读。干净副本复算不需要重建开发用虚拟机或调用智能体。

```sh
python3 -ISB experiments/skill-delivery/verify.py
cd experiments/oneshot
python3 -ISB test48.py
python3 -ISB test_stats.py
python3 -ISB verify48.py --replay
python3 -ISB distance.py
python3 -ISB stats.py
python3 -ISB followup.py
python3 -ISB viewer.py
python3 -ISB export.py
python3 -ISB delivery.py --new "$(mktemp -d)/kit"
```

- verify48.py 检查入口预算、每次工作区继承、材料分配、冻结摘要、抽样和干预顺序。加 `--replay` 重算示范、主样本、邻例、见证、每个单步分支、选择和实际执行。只比较决策、画面、说明和终局等确定性数据。原耗时不覆盖。
- distance.py 另对全部可达决策状态做动态规划复核最少修改次数，逐开局重置缓存。另查示范、主样本和邻例与两档生成器种子 0 至 3999 的重合。该检查不涵盖作者自制生成器的所有临时输入。
- followup.py 事后统计选点差异、低估成功和开发版本，另由原裁判从头枚举 W31 的 46 个节点。它不进行新的正式选择。
- stats.py 核对逐局配对、分母、预测、成本、随机化检验与题级重抽。viewer.py 根据归档动作调用原裁判重建每一帧并比对网页。下载 [oneshot.html](../../docs/oneshot.html) 可离线打开。若装有 Playwright 和 Chromium，可另用对应环境的 `python -IB browser.py` 在两个宽度遍历页面。
- export.py 解压现有实验版，在空环境中核对文件、两档回放及可解性。delivery.py 在新目录重打包。原始收据和网页可逐字节核对。
- 在带 Git 历史的完整检出中还可运行 `python3 -ISB timeline.py`，核对各冻结版本的内容和先后关系。时间戳只辅助追踪，不能证明独立保密。
- 建库、创建和写入选项用于首次记录。复核不再抽种、不调用新开发者、不覆盖档案。

## 从一个失败追到全部材料

1. [主协议](protocol.md)与[计分细则](freeze.md)约定抽样、回退和方法。三位[作者](authors/)收到[任务说明](author.md)和 [desk.py](desk.py) 中各自的方向。题面、原程序、参考程序、作者的限制说明见 [tasks](tasks/)。[开发示范](examples/)与[输入摘要](inputs.json)均先于正式抽样。
2. [组别](arms.json)为每题 0、1 两个独立身份随机分配。B、C 各收到 [picker.md](picker.md)、题面、基线和一个开发例，C 多 [cue.md](cue.md) 中一句。选点器和说明见 [pickers](pickers/)。作者和开发者的 .json.gz 均为 gzip 压缩的 JSON 字典。每个文件按原文字符串保存，call-xx.json 有代码、日志、工作文件快照和客体检查，含封卷前草稿。展开的源码统一行尾空白。用下列命令只读查看一次入口。

   ```sh
   gzip -dc authors/setW.json.gz | python3 -c 'import json,sys;print(json.load(sys.stdin)["call-08.json"])'
   ```

3. [正式抽样](bank/draw.json)所指版本已锁题。bank 内每题 .json.gz 包含全部胜负、每一次邻例尝试和回退选择。[truth](truth/) 逐局保留搜索统计、参考结果、所有单步替换的运行记录及可行路径。编号从 00 起。用下列命令查看 P41。

   ```sh
   gzip -dc truth/P41.json.gz | python3 -c 'import json,sys;d=json.load(sys.stdin);print(d["edits"],d["demo"]["actual"])'
   ```

4. [decisions](decisions/) 中每项记录源码和输入摘要、原始返回、预测与时间。[全批选择](predictions.json)先入库，再按 [启动记录](results/start.json) 逐项执行。[结果](results/) 中 tape 每行依次是动作前的 RGB（Base64）、原建议和理由，actual 是实际动作。统计和网页均保留原失败。任何程序修订需另立任务。
