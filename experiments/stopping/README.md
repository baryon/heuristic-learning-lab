# T11 · 能根据读数选点并主动停查吗？

[研究报告](../../docs/13-stopping.zh-CN.md) · [逐台对照](../../docs/stopping.html) · [事前约定](protocol.md) · [统计汇总](summary.json)

## 复核

在仓库根目录使用 Python 标准库。原始运行采用 Linux x86-64 和 CPython 3.14.4。

```sh
python3 -ISB experiments/stopping/test_stopping.py -v
python3 -ISB experiments/stopping/score.py
python3 -ISB experiments/stopping/viewer.py --check
python3 -ISB experiments/stopping/run.py rerun
```

四条命令依次测试重排、重置和计分，按每台真实设备重新核对轨迹，核对离线网页，重新运行两份程序及全部固定对照。最后一项按字节比较生成的取件、读数和判定。以上命令都不会重写记录。

## 档案

- [开发说明](brief.md)为两名独立开发者起初可见的全部材料。两人使用同一模型，分开的上下文，共享主机，隔离依靠任务指令。开发用时未配平，允许自行穷举和离线试验。[开始记录](record/lock.json)和[交付记录](record/freeze.json)为本地时间与摘要，没有外部预注册。
- B 的[程序](programs/B.py)、[说明](record/B-note.md)和[新固定方案](record/B-fixed.txt)。C 的[程序](programs/C.py)、[说明](record/C-note.md)和[新固定方案](record/C-fixed.txt)。两份旧方案来自 [T9 的 B](../cabinet/record/B-plan1.json) 和 [T9 的 C](../cabinet/record/C-plan1.json)，对应相同字母的历史开发线，作者为不同会话。
- [原始记录](record/)按作者与排期分文件。auto 为自主，fixed 为新固定，prior 为旧固定。i 取 0 至 14,399。将 01234 的 120 个排列按字典序排列，i 整除 120 及余数分别索引从位置 3、4 取出工具时的重排。tape 和 slots 为所取工具和实测位置，保留前导零。decision 为最终提交的十位规则、未判定标记或异常标记。未判定用短横，异常用感叹号。
- [设备](world.py)只在[父进程](run.py)按真实排列运行。[独立子进程](channel.py)通过标准输入仅收到此前的取件和读数。每条相同历史只问一次，按真实返回值把设备分组递归展开。程序由此执行一棵确定性决策树，作者可以预计算题面给出的候选空间，执行器不提供剩余候选数。
- [计分](score.py)按另一套放回实现逐台从 01234 重算。先检查相同读数历史下的下一动作相同，包括停止和声明的规则。因此有相同读数前缀的设备恰是与该时刻行动和观测相容的设备。对每个前缀计数即可核对何时首次只剩一个候选。用尽机会的固定方案会保留已经唯一的答案，其成本可直接由固定早停组的最终成功数复算。
- [档案摘要](archive.json)校验除摘要本身和 Python 缓存外的本目录文件，跨轮依赖按开始记录核对。

## 字段

results 里的 cost、pulls、unique_cost、forced_cost 都是 14,400 台的合计。cost 对成功用实际次数，对其余记 17。pulls 只记实际次数。unique_cost 假定沿相同取件路径在首次唯一时立刻交出正确答案，forced_cost 用来表示固定方案用满预算时的成本。自主方案没有真实执行强制继续，不依据该字段评价自主程序的继续行为。wasted 是唯一后继续取件次数。early 是证据不足仍下结论的台数，lucky 是其中恰好猜对的台数。wrong 含过早且猜错的判定。histogram 依次为成本 1 至 17 的台数。

reduced 和 flat 为立即降低与未立即降低候选数的取件总次数。missed_split 统计后者中存在其他可立即降低候选数的工具的次数。首步及重置后首步不可能立即降低候选数。depth 逐步记录走到此步的设备数、不同历史数与工具选项。differences 按自主减新旧固定对照的成本计算，better 表示自主成本更低。
