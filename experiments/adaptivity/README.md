# T40　短预算下动态调整测点

[研究报告](../../docs/42-adaptivity.zh-CN.md) · [回放](../../docs/adaptivity.html) · [事前协议](protocol.md) · [T39 推断程序原件](../induction/rep2/versions/A1/policy.py)

在仓库根目录运行。复验读取封存的设备和计划，不会重新抽样、覆盖结果或修改 T39。

```sh
python3 -ISB experiments/adaptivity/verify.py
python3 -ISB experiments/adaptivity/test_lab.py -v
python3 -ISB experiments/adaptivity/verify.py --full
```

第一条命令核对执行顺序、SHA-256、样本排除、所有预排位置、全部已提交预测的评分与配对区间、上限见证组合和回放。第二条检查校准样本及小型可直接枚举的问题。最后一条额外重跑 9,600 局，按每一步核对请求、实际读数、预测、控制与解释，并重新运行两套独立枚举。另可运行 `python3 -ISB experiments/induction/verify.py` 核对前一轮。

复验环境为 Linux x86_64、Python 3.14.4、g++ 15.2.0。完整复验和校准测试需要 libseccomp.so.2、C++17、OpenMP 和可执行的临时目录。程序使用 12 个工作进程或线程。时延保留第一次实际测量，不要求复跑精确相同。见[干净副本记录](full.log)。

## 分阶段记录

| 提交 | 内容 |
| --- | --- |
| f74584b | 预算、主要比较、样本、误差处理和压力总体检验 |
| 77d4fd4 | 冻结原推断器、采样程序、计分器和第一套穷举实现 |
| 6f0a459 | 抽取 [2,400 台设备](cases.json) 并先封存[全部非动态测点](plans.json) |
| 93b6a6b | [原始调用](runs/)、[逐步成绩](scores.json)和[配对汇总](summary.json) |
| fad78fe | [总体计算](population.json)，按每个初始证据组保存最优预排位置及实际动态结果 |
| 528e765 | [独立核查](audit.json)，另按范围外、已排除两类解释未利用的读数路径 |
| cc6ed64 | 交互回放和复核入口，完整重放从此提交的索引导出 |

[封存目录](seals/)保存执行次序及文件摘要。所有个体数据在同一数组下标对应同一盏灯。前 1,200 台是压力档，后 1,200 台是标准档。回放按档位分别从 0001 起编号。设备种子以十进制字符串保存，完整真值每格按一字节十六进制编码。计划文件中的 initial 是两条位置与值，P、F、R 是后续位置号，位置号等于 7 乘行号加列号。classes 为 P 组在原候选上能区分的联合读数数目。

- [lab.py](lab.py) 构造预排 P、固定几何覆盖 F 和随机 R。P 仅接收两条开局记录，四次采样安排均在开跑前写入。A 的位置来自当前工作进程。
- [trials.py](trials.py) 用 T39 的 RGB 运行器逐局新开进程。actions 的五个元素对应追加 0 到 4 次时的承诺，每个元素含动作和理由，动作包含建议位置、预测表和七个刻度。observed 才是四个新测点及真实读数。第 5 个建议位置不执行。原成品默认仍执行完整七次测量，短预算实验只读取已提交的前缀。
- [analyse.py](analyse.py) 重新构造每帧可见集合与成绩。scores 各组按台、按追加次数排列。left 是事后用 4,848 台真值计算的相容台数。summary 按档位及预算列示四组结果，comparisons 的 better 和 worse 以台为单位，net 是相应分子的差，pp 与 ci 为百分点。halves 是同批样本的前后半段。
- [population.py](population.py) 汇总 36 对初始位置的全部可能情况。[ceiling.cpp](ceiling.cpp) 对每个初始证据组和预算求非动态最优组合。max 为可区分的追加读数向量数，plan 为达到该数的测点，leaves 为实际考察的完整组合数。每个组内的自适应树沿真实分支前进，选点和预测仅使用原推断器的相容候选。perfect_adaptive_decoder 统计沿相同选点能区分的真实路径数，选点本身没有被优化。
- [crosscheck.cpp](crosscheck.cpp) 从完整表重新分组，按反向列序无剪枝重算每个最大值。[audit.py](audit.py) 逐层重新筛选假设，统计 7,056 张宽假设表中未通过出厂检查、或在 T40 抽样前已经排除的预测。
- [viewer.py](viewer.py) 将预测、实际测点和指标打包为自包含网页。下载 [adaptivity.html](../../docs/adaptivity.html) 后用支持 DecompressionStream 的现代浏览器打开。侧边红角表示预测错误，橙框表示下一次实际测量。预算切换会同时更新筛选依据与回放终点。

本轮没有新开发者、再训练或自选交付版。动态与预排比较共用同一份策略，标准与压力分别报告。三档预算共用轨迹，不得把各预算视作独立重复。
