# Webots 第二阶段 · 路线与隔离预检

[研究报告](../../docs/49-track-design.zh-CN.md) · [离线回放](../../docs/webots-tracks.html) · [预登记](protocol.md) · [原始汇总](results.json) · [轨迹诊断](tracking.json)

## 本地复核

在仓库根目录执行。默认路径只用 Python 标准库，不要求 Webots、网络或显卡。请保留断言。运行时会解压并核对全部图像，需少量临时空间。

```sh
cd experiments/track-design
D=$(mktemp -d)
python3 -ISB check.py > "$D/static.json"
cmp static.json "$D/static.json"
python3 -ISB check.py "$D/scenes"
diff -ru scenes "$D/scenes"
python3 -ISB audit.py > "$D/check.json"
cmp results.json "$D/check.json"
python3 -ISB verify_desk.py
```

- [交错斜门](families/G/contract.md) 和 [长短拍回湾](families/V/contract.md) 都可手写合法参数。先调用 road.parse 及 validate，再用该题的 family.scope 判断。构造器接受任意长度列表，题族另限形状与数量。通用预检要求桩与中线的法向净距至少 144 mm，两题范围均满足。故意封路的碰撞负控单独绕过净距检查。有效性最终取决于同接口可行性见证。
- [作者清单](authors/manifest.json) 记录时间、原始包和整理后的文件摘要。authors 下的两个 gzip 文件各包含该角色的邀请、说明和按序调用的 JSON 原文，含入口代码、可见输出、客体系统记录与每次文件状态。解压后再用 json.loads 解析各次调用。整理副本只规范空白。接收材料只含任务相关文件。
- [check.py](check.py) 固定选取 0、1、2、53、97。2 和 97 属扩展。每题每层 0 至 5999 的有序生成流摘要及非法输入检查在 [static.json](static.json)。[compiler.py](compiler.py) 结合已锁定的上游基础世界生成完整 .wbt，原始 JSON 在 [scenes](scenes/)，每次运行记录 world 摘要。模板不随仓库再发布。
- [controls-v0](controls-v0/) 对应 [早期裁判](legacy/bench-v0.py)，[controls](controls/) 与 [public](public/) 对应 [修正裁判](bench.py)。每次都从新目录启动。每个批次的 source.json 和 environment.json 锁定脚本及环境。每局清单的 files 指向同目录 blobs/摘要.gz，摘要为解压内容的 SHA-256。控制组启动时间和归档耗时分开计。原始驱动进程的文件与网络拒绝探针应为 13 和 1。软件渲染及用户名回退告警见 webots.log。
- rgb.raw 连续存放 RGB，每帧 57,600 字节。actions.jsonl 每行是从零开始的帧号、仿真时间、左右轮速、两电机设置回读、BGR 摘要和推理秒数。ticks.jsonl 每行是物理步、仿真时间、x、y、航向、z、接触车身部件编号、实体接触桩号、几何接触桩号、已过检查点数、状态，修正版另存桩侧接触明细和车侧高于 2 mm 的接触点。步 0 对应静置 0.4 秒后的状态。步 5i 的相机图像决定其后最多五步的动作。score.json 保存终局、步数、帧数和节点编号映射。
- [audit.py](audit.py) 从轨迹复算终局，使用与仿真相同的几何代码。另从车身四角、两端接触坐标、电机和时钟交叉检查。默认不执行驾驶器。max_xy_m 只在输出时保留 12 位有效数字。旧版 3.9 与 3.14 的未舍入汇总均在 legacy 下。

## 实际启动和隔离重放

按[第一阶段](../webots/README.md)准备固定 Python 3.9、Webots R2027a 和上游源码。下面从本目录开始，W 和 D 都指向本地绝对路径。脚本不覆盖已有输出。复算存档只运行 audit，重新启动则运行 run。全新测量的时间和压缩字节数会变化。

```sh
D=$(mktemp -d)
W="$D/kit"
bash ../webots/setup/linux.sh "$W"
(
  export PATH="$W/tools/usr/bin:$W/run-env/bin:/usr/bin:/bin"
  export LD_LIBRARY_PATH="$W/tools/usr/lib/x86_64-linux-gnu"
  export WEBOTS_BIN="$W/tools/usr/local/webots/webots"
  python -IB audit.py --src "$W/upstream" > "$D/replay.json"
  cmp results.json "$D/replay.json"
  python -IB run.py "$W/upstream" "$D/controls" controls
  python -IB run.py "$W/upstream" "$D/public" public
  python -IB audit.py --src "$W/upstream" --public "$D/public" > "$D/new.json"
)
```

可用 `"$W/run-env/bin/python" -IB plot.py` 从存档重建 tracking.json 和 docs/webots-tracks.html。需要 Playwright 与 Chromium 才能运行 browser.py，直接打开回放文件无需任何依赖。只展示首次启动。车轴偏移按到中心折线最近线段的有符号距离计算。

## 客体和代理复测

宿主使用 Ubuntu 26.04 x86-64、静态 /usr/bin/busybox、Python 3.14 标准库、ldd 及 apt 包索引。vm/setup.sh 下载并校验 [11 个包](vm/packages.txt)，不需 sudo。机器启动时由宿主拼接 initramfs。作者入口 vm/desk.py 在每个新目录与 machine.py 并置，runtime 存绝对客体目录路径，brief 取自对应原始作者包。首次与后续调用都以标准输入提交 Python。此入口只供设题。

```sh
bash vm/setup.sh "$D/guest"
(
  export PATH="$W/tools/usr/bin:$W/run-env/bin:/usr/bin:/bin"
  export LD_LIBRARY_PATH="$W/tools/usr/lib/x86_64-linux-gnu"
  export WEBOTS_BIN="$W/tools/usr/local/webots/webots"
  python -IB isolation.py "$D/guest" "$W/upstream" "$D/probes"
  python -IB verify_desk.py "$D/probes"
)
```

[broker.py](broker.py) 是宿主预检入口，仅在可信调度器内绑定账户、题目、驾驶器和计费目录。客体只能请求本组已有记录、发送单个场景和预测或提交文本。先持久化再执行，重复请求按编号和内容返回同一结果。未完成或中断的请求不自动重扣，不提供中间画面。试跑限 1、交件限 2 是故障注入参数。预检未实施正式比较的配对、token 或跨轮编辑预算。开发包只含 3 个公开示例，各有三帧、完整指令和终局。驾驶器源码供阅读，由代理在固定环境执行。测试者无权把程序或文件路径交给仿真器。

[初次失败与诊断](isolation-v0/) 和 [修正后的测试账户](isolation/) 全部公开。exchange.json 记录实发包摘要、请求和客体可见输出。故障账户特意缺少上游路径。空账本恢复和重试只验证此小规模流程。正式部署前必须另行控制外层工具权限、会话身份、记忆和宿主访问。不能把拥有整个宿主文件系统的模型直接接入预检脚本来宣称盲测。
