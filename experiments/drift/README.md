# T27 · 单次检查与隐藏的复发率变化

[正文](../../docs/29-drift.zh-CN.md) · [逐台回放](../../docs/drift.html) · [事前约定](protocol.md) · [汇总](summary.json)

## 重跑

仓库根目录，Linux 和 CPython 3.14.4 标准库。保留 T23 至 T26 目录。运行器直接加载本机已归档的提交，没有安全沙箱。以下命令只读封存档案。

```sh
python3 -ISB experiments/drift/test_drift.py -v
python3 -ISB experiments/drift/score.py
python3 -ISB experiments/drift/viewer.py --check
python3 -ISB experiments/drift/trial_drift.py rerun --jobs 16
```

[第一次封存](record/lock0.json)包含[共同题面](brief.md)、[生成器](factory.py)、协议、封存程序和 T26 依赖摘要。B、C 在独立上下文与工作目录中开发，共用机器和模型，按指令隔离。[第二次封存](record/lock1.json)加入[运行器](trial_drift.py)、[B 程序](record/B/policy.py)与[说明](record/B/note.md)、[C 程序](record/C/policy.py)与[说明](record/C/note.md)，之后才抽[新种子](record/seeds.json)。[回执](record/receipt.json)记录本机时间和压缩文件摘要。无外部预注册。

## 读数和复核

[原始记录](record/series.json.gz)为 gzip 压缩的 JSON 数组，按种子排列。每块按作者、情境、安排索引。字段 usual 每台一个字符。proposal、slots 各按每台十二个字符拼接，前者是程序提议的实验，后者是实际返回读数。auto 照提议执行，usual 使用当台常规目标 x、下一编号 y，依次取六次 x、五次 y、一次 x。双方均按实际实验更新。每台真相、旧件、铭牌和隐藏概率由种子还原。error 记录执行失败。每系列超时六秒，命名空间独立，状态仅用压缩 JSON 传递。

[评分器](score.py)在正常和五种单件异常条件下计算每种实验的读数，核对唯一可检验目标和实际反馈。首次收到不同反馈的当台及以前，rise 与 low 的选择应完全一致。pulse 与 rise、fall 与 high 也在各自共同阶段核对。每台只奖励读数证实的故障。程序看不到漏检、得分、其他目标反馈和隐藏概率。

- main 为升高后 96 台每系列自主相对常规多检出数，按种子配对重采样。totals 是 128 个种子之和。first、before、after、back、full 指前 96 台、a 前 96 台、从 a 或 b 起各 96 台和全程。a、b 是第一和第二个可能变化点，在不变环境也沿用方便比较。
- advice、old、hit、changed、test_old 为建议查旧、实查旧、命中、偏离常规目标、改查旧件的次数。would 是按本组记忆当台执行常规建议可得的命中。wins、losses 是偏离带来的当台新增和损失，不能替代两次独立运行的全程差值。missed 是漏掉的旧件复发，errors 是异常尾部台数。refs 列出固定跳过、固定检查旧件、只知当前概率的参照和实际故障台数。
- up、down 从 a 算起，return 从 b 算起。already、opposite 分别统计之前十台的常规建议已符合目标、符合相反方向的系列数。reached 统计之后 96 台中至少出现一个达标十台窗口的系列数，delay 是这些窗口第一次完成的相对台数之和。reversed、lag 只算此前明确持相反建议且后来达标的系列。fork 中 signal、revision 记录从 a 到最后出现首次读数、常规目标分歧的系列数及相对台数总和。未转向不进入等待均值。

[文件摘要](archive.json)覆盖本目录除摘要自身与 Python 缓存外的文件。交互页由 viewer.py 生成并单独核对。
