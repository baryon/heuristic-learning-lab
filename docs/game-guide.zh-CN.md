# 用 Codex 启动，靠本地程序玩完整局

本仓库有两个可以运行的游戏 Skill 和一个由 Codex 驱动的改进 Skill。Python 3.10 以上，核心代码只用标准库。演示用原创的棋盘和回合制规则，不能控制任意第三方游戏。与独立的研究任务书分开放置，避免给从零生成的实验泄露答案。

## 看一局

直接在浏览器中打开 [信号探测](../replays/signal/replay.html) 或 [航道拼合](../replays/drift/replay.html)。支持暂停、变速、单步、选局和拖动。每个文件包含种子 3–12 的十局，信号探测第一局有真实的二选一失败。离线回放是本地程序生成的记录，没有实时模型调用。

## 在 Codex 中用

把包含隐藏目录 .agents 的仓库根目录作为项目打开。也可以把 .agents/skills 下所需的目录复制到自己的项目同名路径，保留已有的文件。显式指定名称即可区分游玩与重新学习。

- `$play-signal-field 玩 10 局扫雷类游戏，保存回放和失败记录。`
- `$play-drift-blocks 让本地程序玩 10 局，每局 80 块。只在结束时汇报。`
- `$improve-game-skill 研究航道拼合的失败，改进一轮。保留旧版本，用新开局对照。`

启动与总结可能需要 Codex 模型。启动之后每一步都由固定程序算出。改进 Skill 是驱动 Codex 研究与改写的说明，不是常驻后台服务。完整的跨任务自动生成器由[研究任务书](../prompts/Codex_Heuristic_Learning_Skill_Lab.md)定义，尚待实现。

## 用终端直接运行

在仓库根目录执行以下命令。Windows 可以把 python3 换成 py -3。

```sh
python3 -ISB .agents/skills/play-signal-field/scripts/play.py --episodes 10 --seed 3
python3 -ISB .agents/skills/play-drift-blocks/scripts/play.py --episodes 10 --seed 3
python3 -ISB .agents/skills/play-signal-field/scripts/play.py --verify replays/signal/episodes.json
python3 -ISB .agents/skills/play-drift-blocks/scripts/play.py --verify replays/drift/episodes.json
```

省略 --seed 会生成新开局。--live 在支持 Tk 的图形桌面实时显示，Space 暂停，Esc 停止。无窗口时使用输出目录里的离线回放。--limit 为步数或落块上限。每批保存摘要、逐帧结果和回放，出现失败时另存失败记录。

## 结果与边界

信号探测为 8×8，中心九格保证安全。以下每组各 1,000 个新布局。记录齐全，两个策略使用相同开局。三组之间没有重复的隐患布局。

| 场景 | 局部对照 | 完整策略 | 至少一次需要猜测的局数 |
|---|---:|---:|---:|
| 普通随机 8 隐患 | 865 | 952 | 113 |
| 高密度 12 隐患 | 535 | 819 | 422 |
| 独立规则可推导 8 隐患 | 1000 | 1000 | 0 |

执行 `python3 -B benchmark.py` 可重算 signal_results.csv，会覆盖这份结果表。该测试直接调用策略函数，输入可见棋盘与公开的隐患总数。第三组由独立的相邻计数与全局计数传播器从 1,528 个开局中筛出。筛选过程不调用参赛策略，无法认证的布局并非一定无解。两个策略在这一组都全过，说明这一组较容易。不能将此成绩外推到所有布局。

另执行 `python3 -ISB check_rgb.py` 可以通过独立的 RGB 策略进程重跑两组 8 隐患测试，2,000 局、26,477 步，逐局胜负与记录一致。12 隐患是可见状态评测的难度变体，默认显示程序固定为 8 隐患。航道拼合的真实一轮优化及留出集在 research/experiment.md。

## 程序边界

引擎将公开棋盘绘制成固定主题的 RGB 小图，策略子进程只收图像字节，读固定像素模板后调用 policy.py。界面回放另行排版。工作进程清空模型凭据，加载后通过 Python 审计钩子拒绝常见的文件、进程及网络操作。该措施只用于审查这些已知脚本，不是能安全执行不可信代码的系统沙箱。

已执行无桌面模式、一次命令启动批量游戏、独立策略动作复算，以及移动和桌面尺寸下的离线回放检查。未验证图形桌面的 Tk 直播、系统级断网或另一台设备上的 Codex 自动发现。运行时无须加载模型、安装游戏、访问云服务或购买 API。
