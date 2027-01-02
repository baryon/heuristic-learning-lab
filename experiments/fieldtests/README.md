# T45 · 测试者能否自己发现失效条件

[预注册](protocol.md) · [任务书](../../prompts/Codex_T45.md) · [研究报告](../../docs/47-fieldtests.zh-CN.md)

B 的复核见 [验证时机实验](timing/README.md)。[干净副本执行日志](clean.log) 同时覆盖 A 和 B。

## 离线复核 A

从仓库根进入本目录。用 Python 3.14 标准库。默认逐局执行冻结程序与裁判，核对摘要、计费、受限入口记录、评审触发的复核、已交卷生成器和随机分派。加 --generators 会在 Linux x86-64、Landlock ABI ≥3、libseccomp.so.2 和系统 Python 下另外执行归档生成器，要求本机沙箱可用。原始输入不经 shell 执行。

```sh
cd experiments/fieldtests
python3 -B host/preflight.py
python3 -B host/challenges.py
python3 -B host/verify.py --generators
python3 -B host/tally.py
python3 -B host/show.py u580
python3 -B host/show.py u580 final.json
python3 -B host/show.py u580 log/b1/in
python3 -B host/show.py u580 1
```

最后一条可换任意开发编号、尝试序号，直接回放原输入。交件例的最小回放集合为 data/examples.json.gz，按评审编号取 pair、results、claim。保留提交者给出的最小变化及未能最小化的例子，不保证全局最小。host/challenges.py 逐一验收原始挑战对，包括两条专用可见见证。输出中的 fixed witnesses 专指三个通用策略或吊机路径。

## 数据从哪里来

- tasks/L 与 tasks/C 下的合同、开发样例、可见程序、实际程序和裁判分别冻结。首次发包发生在修复 JSON 示例的格式化转义以后。此前目录尚未交付，未计开发。host/issue.py 与 host/blind.py 仅复述一次性发包过程，不在复核中重抽。
- locked.sha256 和 draw.sha256 对应 data/ 中的分组、种子、挑战、来源和复核抽样。preparation.sha256、submissions.sha256、verdicts.sha256 对应独立角色档案。每个角色的完整外部目录存为 data/roles/编号.json.gz。解压后按相对路径取 text、Unix 修改时间 time 和 sha。invitation 是外层消息，开发组名称就是 u 编号，其他代号见 data/roles.txt。平台回执不含开发理由，实际材料、工具输入、可见输出和交付正文均已留存。系统内部推理不可获取。
- inventory.csv 给出接触范围与时间。开发者只有入口，pack 是实际题面、工具说明和模板，config 是限额，目录内的裁判文件仅宿主可用。log/b*/in 与 out 逐轮记录，worker/calls 为无程序权限的隔离生成器。log/N.intent 在第 N 次生成前持久化，N.pair 和 N.result 是两局输入和含见证的判定。final.json 为未改动交件，interruption 是中断处置。读者的 interpretation.md 原样进入对应包。
- attempts.csv 展开每次计费。scope_win_hits 是逐局范围及成败，光台另有命中行数。invalid 是任一场景无效或整次生成失败，contrast 仅表示有效通过对失败。steps 是实际执行动作或光台决策，空路径为零。开发数、配对差在 developments.csv、contrasts.csv，空值表示缺失。first 和 first_core_new 是最终被确认的稳定主张所引用的最早尝试序号，分别覆盖所有来源及原合同新机制。未提交的早期命中不追认。
- data/fresh.json.gz 是交卷后原版及三个新 seed 的隔离工作记录。revC、revL 的 desk/cases.json、replay.json、verdict.json、seal.txt 是匿名输入、独立复核、裁决与封条。decisions.csv 将裁决与解盲后的 data/source.json 关联并按提交时刻给出首提顺序。可按 task、scope、cluster 查找跨组独立重现。stable 是通过的主张数，core/extra 才是排除公开已知和组内重复后的机制数。两种数不应相加。
- 三次流中断仅请求原上下文用原预算最后一次入口封卷。u517 与 u394 成功；u874 仍失败，所有开发测试保留，不能当成零发现。另有常规零交件或零新发现时也不追加测试。
