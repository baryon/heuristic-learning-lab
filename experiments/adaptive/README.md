# T36 · 根据失败证据选择供水策略

[研究报告](../../docs/38-adaptive.zh-CN.md) · [实验协议](protocol.md) · [选型依据](decision.md) · [结果](summary.json) · [交互回放](replay.html)

## 运行与复核

在仓库根目录运行。交付包只依赖 Python 标准库和单独提供的可信[任务目录](../method/tasks/1/)。隔离测试使用 Linux x86-64、Python 3.14.4、libseccomp.so.2。每个策略工作进程只接收 RGB。压力组示例使用已公布的独立验收开局，结果应为 3/10。

```sh
python3 -ISB .agents/skills/play-delta-water-pacts/scripts/run.py --task experiments/method/tasks/1 --episodes 10 --stress --seed 8769062272215625222
python3 -ISB experiments/adaptive/verify.py
python3 -ISB experiments/adaptive/verify.py --full
```

第一条命令打印回放路径。去掉 --stress 即标准组，去掉 --seed 可抽新开局。第二条校验已封存的文件、开局去重与阶段顺序，复算决策与汇总。第三条还重训两套参数、重跑分歧实验和全部正式局、比较动作与轨迹、复核事后上界、重建包、检查禁网执行并运行七项测试。需要 C++17、OpenMP、strace、Landlock ABI ≥ 3 和 seccomp。记录环境为 Ubuntu GCC 15.2，重训要求生成的模型文件逐字节一致，其他编译器的浮点运算和标准库抽样可能不同。已保存的程序运行不需要编译器。

## 从原始数据追到结果

- [主机](host.py)使用 T31 原运行器。cases 下每条 games 为档位、种子、case_id，runs 下的同名组逐行对齐。训练组额外保存解码后的决策前可见字段。动作从 0 计，分数为终局分，us 和 cold_us 为微秒，peak_kib 为单策略进程的 VmHWM。仅使用收据中标明的本地时间作顺序核对。
- [定向实验](probe.py)只使用旧版在新训练样本的可见前缀，后续用独立仿真。counterfactual.json 内每个分数对先为 G0 蓄水，后为即时送水。模拟源为 360000 加训练索引。[训练器](train.cpp)从公开分布合成训练局，另有 [V2 训练器](v2/train.cpp)。模型文件 model.jsonl、v2/model.jsonl 逐行记录尾部天数、拟合及留出误差、系数和数值核对样本。[生成代码](build.py)把选用的系数逐字嵌入策略。单独重训可用 `python3 -ISB experiments/adaptive/learn.py` 和 `python3 -ISB experiments/adaptive/v2/learn.py`，默认只比较，不覆盖。
- [第一版](v0/)与 [V1](v1/)、[V2](v2/)、[V3](v3/)、[V4](v4/)、[V5](v5/) 保留源码、差异和复盘。判定见 [revise.py](revise.py) 和 [choose.py](choose.py)。[验证说明](selection.md)记录同名模块冲突和启动入口。复现请用 verify.py。开发入口 stages.py 仅用于封存步骤，直接运行 choose.py 可能和 G0 的 metrics.py 重名。
- [选中版本](freeze.json)和[交付判定](delivery.json)分别在盲测前后固定。G0 与 V0 的变化只在预测函数及配套系数。[诊断](diagnose.py)在定版之后才读取完整订单，用原有离线程序检查每步最高可得分。bounds.json 中每个数组含初始和 12 次动作后的上界。它们不能用于再训练或重选。
- 六对回放顺序为训练 17、29、15、51 号和压力盲测 1、3 号。[交付包](../../.agents/skills/play-delta-water-pacts/)与[另立的开发入口](../../.agents/skills/build-adaptive-rgb/)各有 SKILL.md。可在临时目录重建同一交付包，以下命令要求当前目录为仓库根目录。

```sh
tmp=$(mktemp -d)
python3 -ISB .agents/skills/build-adaptive-rgb/scripts/bundle.py --task experiments/method/tasks/1 --policy experiments/adaptive/v0/policy.py --expected 55adaf4828d3bf9f0ae046e4c6dba59f0a71602c907e9a92fce89678d36fffe0 --version v0 --route hybrid --weights COEFFICIENTS --out "$tmp/play-delta-water-pacts"
python3 -ISB "$tmp/play-delta-water-pacts/scripts/check.py"
```

## 离线与独立调用

[accept.py](accept.py) 在临时目录仅复制技能和两个任务文件，清空环境，用 T30 的 guard.py 限制文件访问与网络。strace 记录新建进程、网络及文件调用。每组一次启动，逐局子进程只保留本地通信。逐步检查分数、动作、理由、RGB 及摘要。可加 --scan 在本机 Codex CLI 上再次测试 skills/list。查看 [标准证据](offline/standard/evidence.json)、[压力证据](offline/stress/evidence.json) 和 [发现记录](offline/discovery.json)。

两个新上下文各收到独立的临时项目，项目包含本轮两项技能、原生成器和织布技能、供水任务。明确指明本地技能目录，禁止外部服务和改动源码，未告知预期成绩。两条请求分别为

> 用 $play-delta-water-pacts 从种子 398360926520756782 开始连续运行 10 局标准任务，存到 batch，给我胜局数。

> 帮我连续玩 10 局三角洲供水公约的压力关，从指定种子 8769062272215625222 开始，保存回放到 batch，告诉我赢了几局。

两次都选择了 play-delta-water-pacts，分别为 [7 胜](offline/explicit.json)和 [3 胜](offline/natural.json)。直接命令行为 scripts/run.py 加 --task、--episodes 10、--seed 和 --out batch，后者还加 --stress。独立上下文只负责启动和核对。其结果与上述禁网运行逐步一致。指明目录的调用试验只覆盖这两句，自然语言请求的自动路由没有覆盖任意用户场景。验证脚本检查两次留档，无法重现模型生成过程。

[旧实验回归命令](regression/check.sh)以仓库根目录为工作目录，比较[前](regression/before.log)和[后](regression/after.log)的输出，忽略单元测试耗时。
