# Webots 公开预试与复核

[主持人协议](protocol.md) · [决策依据](decision.md) · [流程异常](incidents.md) · [研究报告](../../docs/50-track-pilot.zh-CN.md) · [配对回放](../../docs/webots-pilot.html)

[跨任务迁移建议](transfer.md) · [来源登记](known.md) · [独立评审](review/) · [单线变化核对](cross.json) · [有效输入多样性](sensitivity.json)

## 从仓库根目录复核

Python 断言必须开启。以下检查不会开始新一轮开发、抽样或仿真。交付脚本会实际重新打包并运行。应在可信的干净副本内执行。

```sh
set -eu
D=$(mktemp -d)
python3 -ISB experiments/skill-delivery/verify.py > "$D/release.log"
cmp experiments/track-pilot/checks/delivery.log "$D/release.log"
python3 -ISB docs/audits/T45-Webots/recompute.py > "$D/old-audit.json"
cmp experiments/track-pilot/checks/audit.json "$D/old-audit.json"
(
  cd experiments/track-design
  python3 -ISB check.py > "$D/static.json"
  cmp static.json "$D/static.json"
  python3 -ISB check.py "$D/scenes"
  diff -ru scenes "$D/scenes"
  python3 -ISB audit.py > "$D/check.json"
  cmp results.json "$D/check.json"
  python3 -ISB verify_desk.py
)
cd experiments/track-pilot
python3 -ISB verify.py > "$D/pilot.json"
cmp results.json "$D/pilot.json"
python3 -ISB qualify.py confirm > "$D/confirm.json"
cmp repeats.json "$D/confirm.json"
python3 -ISB cross.py | cmp - cross.json
python3 -ISB sensitivity.py | cmp - sensitivity.json
python3 -ISB review_check.py
```

也可从仓库根目录直接执行 `bash experiments/track-pilot/clean.sh`，附加运行目录绝对路径参数可重放受限驾驶器并重建页面。

复算包括开发者角色各次实发包的摘要、有效配对登记时间、输入字段与判域、扣费、封存回执、档案完整性、每个图像的通道、电机写入和指令、每个物理步及终局、首次分歧、复核与见证条件。原始动作的耗时不要求复现。轨迹检查复用上一阶段裁判，不能排除同源错误。

## 档案结构

- checks 下有三条交付路径的收据及新旧行为对照。delivery.json.gz 是这次 verify.py --out 的完整目录，逐文件相对路径映射到 Base64 正文。临时小模型的工作源文件随后被脚本用于非法动作测试，最终交付版在 model/play-sensor 内。冻结的外层和内层程序都没有修改。
- controls 保存重新启动的四局及费用。mock 是字母排序假题的进程中断、重试和提交记录，含宿主临时标记和三个隔离客体探针。另用临时账户单独试过入口脚本。试跑账本与提交收据分别计数。
- public 下两位试验者各有 ledger.json、packet.json、invitation、seal.json、报告和原始调用。calls.json.gz 解压后按文件名取原文，再用 json.loads 解析。work 是该次结束后保存的脚本和文字，收到的文件由上一份 work 加当前题包、已完成摘要和可选 view.json 生成。request 是本次请求，reply 是代理可见响应，sent 是调用前实发摘要。历史消息、主持人的文字和旧记录不入包。日志涵盖所设入口，无法证明平台侧不存在其他访问。
- 每笔配对费用在判域前写入 ledger。a 指对照，b 指变例。results.json 中的 tier 按编号分配，随后复核两侧实际范围。diff 中的 first 为从零起算的首个不同帧，counts 为共同帧内的差异数。依次检查完整 RGB、第 55 行、亮点集合、离中心最近的左右列、两列之和以及左右轮速。某侧无亮点时列和置空。命令可能受此前局内状态影响。最近桩距通过整车与圆柱逐步复算，峰值偏移按车轴到最近中心线弦段的距离。它们都不参与选号和正式裁决。
- confirm/draw.json 固定提交后随机取得的种子。每项单独用新客体运行被冻结的函数，保存输入、生成器输出和问题。inputs.json 中 0 表示原对，1–3 表示随后生成的对。charges.json 为逐局预扣记录，runs 下的 ac、bc 为待测，aw、bw 为原见证，末位为重复编号。[第二阶段格式](../track-design/README.md)定义所有物理记录与压缩内容寻址，RGB 原图、姿态和轮速全量保留。
- 规范化时按实际弧长等距取 1,001 个中心线位置和朝向，将桩列表转到世界坐标，记录初姿与路宽，精确到 10⁻⁶。另计入排序后的标线与材质。分别统计几何相同、渲染参数相同、图像流相同与轮速相同。只因道路相同不抹掉标线变化。新复核对任一侧如与开发集、公开输入、已复核新输入的规范场景或完整待测图像流重复，则不能用来确认。近似但不同的变化在匿名机制评审和后置来源匹配再汇总。sensitivity.py 只在事后检查三份新变例，分别按完整输入、去尾直段和配色后的道路、程序读取行、阈值亮点、选点和轮速逐层分组。
- repeats.json 汇总每组重复、候选与见证的结果、分歧点和抽样姿态。numeric_gate 仅表示达到了次数和可行性条件。匿名复核和后置来源匹配在 review 目录，各有独立档案与裁决。完整封存的调用文件经 gzip 压缩，不运行其中的代码。

## 实际重放和环境

从本目录按[第一阶段指南](../webots/README.md)建立 Webots 运行目录 W，按[第二阶段指南](../track-design/README.md)准备客体目录 VM。固定 Python 3.9、虚拟显示、软件渲染及车体。如下命令从存档逐帧运行受限的原始驾驶器，额外重编所有世界并核对摘要，不调用外部模型。

```sh
(
 export PATH="$W/tools/usr/bin:$W/run-env/bin:/usr/bin:/bin"
 export LD_LIBRARY_PATH="$W/tools/usr/lib/x86_64-linux-gnu"
 export WEBOTS_BIN="$W/tools/usr/local/webots/webots"
 python -IB verify.py --src "$W/upstream" > "$D/drivers.json"
 cmp results.json "$D/drivers.json"
 python -IB qualify.py confirm --src "$W/upstream" > "$D/cold.json"
 cmp repeats.json "$D/cold.json"
 python -IB view.py
)
```

view.py 从原始图像生成独立 HTML，browser.py 用 Playwright 和 Chromium 在断网模式复核。另建目录后可用相同环境执行下列命令复现实验条件，不会重抽种子。最后一条实际运行全部复核局，使用原有 JSON 场景与独立账本。不要将正式比较或秘密材料接入此公开入口。

```sh
(
 export PATH="$W/tools/usr/bin:$W/run-env/bin:/usr/bin:/bin"
 export LD_LIBRARY_PATH="$W/tools/usr/lib/x86_64-linux-gnu"
 export WEBOTS_BIN="$W/tools/usr/local/webots/webots"
 python -IB control.py "$W/upstream" "$D/control"
 python -IB preflight.py "$D/mock" "$VM"
 mkdir "$D/repeat"
 cp confirm/inputs.json "$D/repeat/"
 python -IB repeat.py "$D/repeat" --src "$W/upstream"
)
```

编排顺序为 control.py、preflight.py、allocate.py 与 pairs.py。后两者在受信任主机为两个角色分配外部目录，执行固定程序。collect.py 封卷并提交后才可调用 repeat.py 的 --draw 与 --vm 来生成新的复核输入。原实验严禁再次抽取。court.py 仅在开发与复核完成后按角色打包。试验者和评审均不应从本目录启动自己的代码。
