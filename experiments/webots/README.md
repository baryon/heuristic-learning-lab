# Webots 第一阶段 · Z00 公开回归

[报告](../../docs/48-webots.zh-CN.md) · [双路回放](../../docs/webots-z00.html) · [启动前约定](protocol.md) · [汇总](summary.json) · [环境](records/environment.json) · [原始启动记录](runs.log)

## 不安装仿真器的核验

仓库根目录执行，Python 标准库足够。用 CSV 重算逐步间距、终止时刻、轨迹、轮序和帧时钟，解压 RGB 校验相机通道、帧数与封存摘要。此路径不运行驾驶器，输出 RGB replay False 属正常。

```sh
cd experiments/webots
python3 -IB audit.py
python3 -IB test_audit.py -v
```

每局文件名为 records/重复号-路线.json。0 是未插桩的本机上游参照，1–5 为正式冷启动。每个文件的 files 把逻辑文件名映射至解压内容的 SHA-256。records/blobs/摘要.gz 存一份相同内容。以下例子只在指定临时目录解包一局。

```sh
D=$(mktemp -d)
python3 -IB - "$D" <<'PY'
import gzip,hashlib,json,sys
from pathlib import Path
case=json.loads(Path("records/1-double.json").read_text())
for name,h in case["files"].items():
    b=gzip.decompress(Path("records/blobs",h+".gz").read_bytes())
    assert hashlib.sha256(b).hexdigest()==h
    Path(sys.argv[1],Path(name).name).write_bytes(b)
PY
```

- trajectory.csv 是每 20 ms 的轴心、姿态、路线进度和道路余量。actions.csv 是从 0 开始的帧号、左右轮速、实际左轮速与耗时。上游 Z00 没有左右轮偏置。
- rgb.raw 是发送给驾驶器的连续 RGB，每帧 57,600 字节。ticks.jsonl 逐行记录帧号、仿真时间、采样周期、左右电机回读和原 BGR 摘要。先稳定 400 ms 再开始计行驶时间。000.png 是第一张相机图，scores.jsonl 的 first 是 BGR 的摘要。driver.log 和 webots.log 保存进程探针及渲染告警。参考局只保留原程序产出的首帧、轨迹、动作和相关日志。
- wall_s 从启动 Xvfb 到仿真与显示进程退出，setup_s 和 archive_s 另列。raw_bytes 统计上游每局新建的项目文件，包括世界、计划、控制器副本、抽帧和原始流，不含软件、配置目录或临时运行缓存。compressed_bytes 统计上述留存文件分开压缩且不跨局共享的字节数。added_bytes 计对共享库的增量。summary.json 中各预算数组依次为中位数和最近秩 P95。observed 和 600 分别是按公开路线长度及满 600 帧折算 1,728 局，GB 为十进制。

## 重建软件与回放驾驶器

使用 [hl-driving 固定版](https://github.com/Gelmezon/hl-driving/tree/a3221527030f01614720f0ba94da8bd1d80275fc) 和 [Webots R2027a](https://github.com/cyberbotics/webots/releases/tag/R2027a)。在本机 Ubuntu 26.04 amd64 上验证过下面流程。联网下载只在准备阶段。需要 git、curl、python3-venv、可用的 Ubuntu 软件包索引、xauth、xkb-data、x11-xkb-utils、Mesa 软件渲染、Landlock 和 libseccomp。安装到新目录，不用 sudo。setup/dependencies.txt 记录额外系统包版本和字节摘要，若镜像下架需从对应快照恢复。

```sh
ROOT=$(mktemp -d)
W="$ROOT/kit"
bash setup/linux.sh "$W"
```

脚本验证原始提交和文件，生成 inputs-a322152.zip 本地输入快照，包含世界、两份场景计划、驾驶器和基准程序。上游源码留在本地，仓库发布 [Git 对象、版本与 SHA-256](source.json)。随后在新建进程逐帧输入存档的 RGB，要求输出与每次电机记录逐值相同。以下命令也可单独执行。

```sh
"$W/run-env/bin/python" -IB source.py "$W/upstream"
"$W/run-env/bin/python" -IB audit.py --checkout "$W/upstream"
"$W/run-env/bin/python" -IB viewer.py
```

## 重新启动 Webots

使用新输出目录，保留旧数据。在上游副本抓取记录，固定驾驶器、世界和运行脚本不变。顺序为两次原样参照、五轮单柱与双柱交替先后。measure.py 会先重跑原 check.py 校验历史材料。build.py 只在临时副本调整 Supervisor 的日志和通信进程；guard.py 先装载依赖和只读驾驶文件，再封闭文件系统访问和新建网络套接字，之后才执行驾驶器代码。每次驾驶器都从新进程和重置握手开始。

```sh
(
  export PATH="$W/tools/usr/bin:$W/run-env/bin:/usr/bin:/bin"
  export LD_LIBRARY_PATH="$W/tools/usr/lib/x86_64-linux-gnu"
  export WEBOTS_BIN="$W/tools/usr/local/webots/webots"
  python -IB measure.py "$W/upstream" "$W/new"
  python -IB audit.py --records "$W/new" --checkout "$W/upstream" --save "$W/new-summary.json"
  python -IB compare.py "$W/new"
)
```

最后一条是额外的同机严格比较，要求图像、动作和轨迹一致，忽略程序耗时。换渲染器时先检查本批内的重复性，再解释与历史摘要的差异。可选执行 browser.py 测试本地网页，需 Playwright 与 Chromium。网页本身离线、不加载第三方脚本。

## 保留的预检问题

本机最初没有 Webots、Xvfb 或 GPU 设备。首次启动检查先后报告 libGLU、libsndio、libOpenGL 和 Qt xcb 相关依赖缺失，补入临时目录后通过。setup/smoke.jsonl 前两行为上游原始单柱、双柱，第三行为受限单柱预检。插桩预检时 NumPy 在首次 median 调用中才导入 numpy.ma，导致文件拒读。首次修改未命中生成脚本中的目标行，第二次同样失败，见 setup/first-failure.log 与 second-failure.log。固定为预先导入后通过。事后离线轮速复核的第一版没有把探针所需的 driver.py 放在复核工作目录，触发文件不存在；改用与实测相同的文件名并保持文件禁读。上述工具问题都未更改驾驶器或正式样本。
