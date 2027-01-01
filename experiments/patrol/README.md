# T23 · 普通订单流上的自主复查

[研究报告](../../docs/25-patrol.zh-CN.md) · [逐日回放](../../docs/patrol.html) · [事前方案](protocol.md) · [汇总](summary.json)

## 复核

从仓库根目录运行。参考系统为 Linux，CPython 3.14.4，仅用标准库。trial.py 在本机直接运行已归档代码，没有安全沙箱。复核过程不改记录。按机器调整并发，单流超时为两秒。

```sh
python3 -ISB experiments/patrol/test_patrol.py -v
python3 -ISB experiments/patrol/score.py
python3 -ISB experiments/patrol/viewer.py --check
python3 -ISB experiments/patrol/trial.py rerun --jobs 8
```

[初始清单](record/lock0.json)记录[题面](brief.md)、方案、[生成器](world.py)和[封存程序](seal.py)。T22 原作者继续独立开发，只发给各自本轮题面。工作目录分开，共用主机与模型，按指令隔离。[第二份清单](record/lock1.json)封存[运行器](trial.py)、[B 的程序](record/B/monitor.py)与[说明](record/B/note.md)、[C 的程序](record/C/monitor.py)与[说明](record/C/note.md)。记录为本地时间和文件摘要，没有外部预注册。

第二份清单写完后，封存程序在 Python 隔离模式下找不到同目录 world.py。此前未生成种子或执行评测。显式将本目录放到导入路径后，先 verify(1) 核对两份清单，再执行原 seal.py 末尾的导入和抽样两行，产生唯一一组[基础种子](record/seeds.json)。两次封存文件均未更改。运行器和复核入口已主动设置本地导入路径。

## 读数与评分

[原始结果](record/streams.json.gz)是以 gzip 压缩的 JSON 数组，按种子顺序排列，附[时间与摘要](record/receipt.json)。每个键为情境、作者、安排。日期从 1 开始，变化区间以首日计入、结束日不计入。每天的普通订单和真实状态由种子按 world.streams 还原。读数均确定，每条取件串都从初态重置。

- states 用每一天的状态拼接，减号表示正常，数字代表当天提交的封顶工具，问号表示错误后未完成。checks 按天存实际复查串和读数。miss 是昨日部署状态预测错今日普通作业的日期。error 是程序错误信息。每条流在新命名空间载入程序，每天 choose 与 update 读独立的记忆副本，只有 update 返回的 JSON 记忆能传到下一天。
- auto 由作者程序决定复查日期和内容。periodic 使用同一个 update，固定日期和固定轮换。wait 从一开始就给零预算。base-error 仅在已部署状态对普通订单预测错误时更换状态。后两者不做额外实验。
- [统计脚本](score.py)从种子逐条复核普通订单预测、复查反馈和分配规则。correct 是收工状态准确天数，normal 为真实正常天数，false 为正常日误报天数，false_flow 为有误报的流数，wrong_tool 为变化期报错工具的天数。miss 是普通订单错误数，probes 是复查次数。
- events 为变化段数，hits 为期间识别正确的段数，job 和 test 分别统计普通作业、额外实验出现与正常设备不同读数的段数。guesses 表示在该段首次可辨读数前就报对的段数。wait 是已检出段的首次命中等待天数之和，reads 是这些段从变化当天至检出当天的复查取件总数。eligible 要求恢复前一天仍正确报告变化，back 统计在下次变化或结束前报回正常的次数，lag 为这些成功撤回的等待总天数。相应均值分别除以 hits 或 back。
- paired 的单位是每条 120 天流多报对的天数。以基础种子为重采样单位，保留同组的五个情境和所有对照。10,000 次重抽用固定种子 2301，取升序第 250 和 9,750 项。区间仅描述此生成器和这两份程序。
- [文件摘要](archive.json)涵盖本目录除自身和 Python 缓存外的文件。
