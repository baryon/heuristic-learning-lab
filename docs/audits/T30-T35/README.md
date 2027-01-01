# T30–T35 研究审计与供水逐局复核

[完整审计报告](heuristic-learning-review-T30-T35.md) · [600 个开局的 CSV](T31-water-diagnosis.csv) · [下一阶段课题](../../skill-representation.zh-CN.md) · [Codex 执行提示词](../../../prompts/Codex_Adaptive_Skill.md)

审计基于 [d2abb77](https://github.com/baryon/heuristic-learning-lab/tree/d2abb77c84f35f9ca481d5d2c2885f51203a4c66)。报告和数据按原件归档。这里的复核程序针对报告第 4 节，重算供水任务的分数上界与每一步之后的获胜可能。报告第 3 节覆盖七份导出包，范围更广。

## 复核命令

在可信的仓库副本根目录运行，需要 Python 3.10 以上及支持 C++17 的编译器。默认调用 `c++`，可用 `CXX` 指定编译器路径。编译产物在临时目录中生成，运行结束后清理。

```sh
python3 -ISB docs/audits/T30-T35/check_water.py
```

[复核程序](check_water.py)按 CSV 种子调用[原裁判](../../../experiments/method/tasks/1/judge.py)，让 [G0](../../../experiments/method/exports/1G0/play-delta-water-pacts/scripts/policy.py) 和 [G1](../../../experiments/method/exports/1G1/play-delta-water-pacts/scripts/policy.py) 各自根据 RGB 画面重新决策，核对动作和得分。[离线动态规划](water_oracle.cpp)只在回放完成后读取订单，计算每个实际动作前缀下的最高可达分数。全部通过时最后输出 `OK: 600 cases, 1200 policy traces, 14400 actions`。该脚本直接导入已知策略，只用于核对结果，不能代替隔离条件下的独立执行测试。

## 怎样读数据

| 样本 | 开局 | 全知也无法获胜 | G0 胜局 | G1 胜局 |
|---|---:|---:|---:|---:|
| 原标准 | 300 | 3 | 247 | 245 |
| 原压力 | 100 | 14 | 32 | 32 |
| 新标准 | 100 | 1 | 87 | 85 |
| 新压力 | 100 | 21 | 35 | 36 |

- `sample` 的 `old` 对应 T31 原有样本，`new` 对应这次审计抽取的样本。`index_0based` 在每组从 0 开始。`seed_text` 的首字符 s 用于保留整数精度。
- `oracle_best_score` 是知道完整订单时开局可达的最高分，获胜要求至少 81 分。
- 每个版本的 `first_unwinnable_after_action_1based` 取值 0 表示开局即无法获胜，1–12 表示采取该动作之后首次无法过线，`won` 表示最终获胜。前后分数为可达上界。两列动作序列按实际 12 天顺序记录。

这些订单的真实未来在游玩中不可见。事后发现有更优路径，不足以判断当时的动作不合理。600 个开局已公开，后续研究应另外抽取盲测样本。
