# 5 KB 机器人挑战 · 独立相机标定测试

实验日期为 2026-12-31。研究对象为 [HaochenZhao/myjepa](https://github.com/HaochenZhao/myjepa/tree/e95d4ab2b841a7b1eec80c48d42be0c1657407fc) 的 rgb 版本。此包保留本次运行的自编脚本与结果，第三方源代码和依赖由上游提供。

## 离线复算

在解压目录用 Python 3.9 或更新版本运行下方命令。复算只用标准库。不要加 -O，检查器用 assert 检查记录。

```sh
python3 verify_results.py
```

- paired_plan.json 保存参数、版本和 22 个上游文件的 SHA-256。与[公开配置](https://github.com/HaochenZhao/myjepa/blob/e95d4ab2b841a7b1eec80c48d42be0c1657407fc/reports/rgb/rgb-test-1798549088498491896/config.json)相符。
- paired.jsonl 为全部 1,250 次仿真，包含 250 个不同开局。每次仿真一行。seed 以字符串保存，避免表格软件丢失精度。与 seed 一同看 task、case 两列可追踪配对关系。
- summary.csv 为分任务汇总。trials.csv 为方便筛选的精简逐轮表，使用 case 和 task 配对。原始数值以 paired.jsonl 为准。
- camera_test.py 为测试入口。verify_results.py 复算汇总、检查种子、文件哈希和每个配对的唯一性。SHA256SUMS 用于发现意外损坏。
- reference_first.jsonl 为单独回放的原始五个样例，与主实验无交叉，不合并统计。

## 实验含义

camera_delta_mm 为俯视相机相对原 Y 坐标 −55 mm 的实际平移，policy_delta_mm 是控制器按新机位修正的量。设置为 (0,0)、(2,0)、(5,0)、(−5,0)、(5,5)。脚本仅分别赋值给 rgb.camera.Y 与 rgb.vision.Y。每轮都从原始参数重新计算两者。后一条件使用已知真值，模拟外部重新标定，未让控制器自行校准。高度与朝向不变。相机偏移本身是本次添加的条件，不属于作者承诺的测试分布。

jepa 为排字，cube 为单层旋转，marker 为插笔，buds 为双耳机放入并合盖，push 为两次推移后恢复排字。ok 是原评分器的逐轮结果，errors 可含多个错误标签，并非互斥的因果诊断。worst[0] 为最终判定窗口中最大位置误差（米）。各条件简单合并五个等大任务，独立样本单位是开局。每个条件的百分比用于本次描述，不外推真实环境。

## 重跑 MuJoCo

可用 Linux、g++（支持 C++17 和 OpenMP）、Python 3.13，在新的空目录操作。下例假设当前目录是本包解压目录，已安装 uv 与 git。项目的渲染模块会调用 g++ 编译本地 C++ 扩展。依赖版本按本次实际运行环境列出。

```sh
RESULTS="$PWD"
git clone https://github.com/HaochenZhao/myjepa.git upstream
cd upstream
git checkout --detach e95d4ab2b841a7b1eec80c48d42be0c1657407fc
python3 "$RESULTS/verify_results.py" "$RESULTS" .
uv venv --python 3.13 .venv
uv pip install --python .venv/bin/python mujoco-core==4.2.0 numpy==2.6.0 pillow==13.0.0 imageio-ffmpeg==0.8.2
cp "$RESULTS/camera_test.py" .
.venv/bin/python camera_test.py
.venv/bin/python "$RESULTS/verify_results.py" .
```

测试入口使用 8 个 CPU 进程，输出必须放在没有 paired.jsonl 的工作目录。根种子为原帖编号 2138156935421755597，来自[翁家翌 12 月 30 日的帖文](https://x.com/Trinkle23897/status/2138156935421755597)。不同 CPU 或仿真引擎版本可能影响碰撞结果。若个别记录不同，先核对源码、引擎版本和输入配置，再比较差异。此实验没有使用物理机器人。
