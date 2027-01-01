# T35 首次汇总时漏导入 PARENTS

[原件](analyze_strata.py)与[抽取后四池及压力样本前的收据](../receipts/analysis.json)匹配，SHA-256 为 `d5018710d363ebf517524690a0c7ddbac3810e37c8aadc331d236868b039d8b5`。首次池 13 批和后续 65 批评测都已完成。汇总程序在逐版计算之后、写入 summary.json 之前统计运行状态时报错。以下为报错摘录。

```text
  File "analyze_strata.py", line 175, in analyze
    status = Counter(r["status"] for g in PARENTS+CODES for k in KEYS for r in rows(g,k))
NameError: name 'PARENTS' is not defined
```

[工作副本](../analyze_strata.py)从 design.py 导入两份首版的编号列表 PARENTS，并调用 [correction.py](../correction.py) 检查原件摘要和工作副本允许的两处修改。复用原收据的时间。没有改动抽样、判定、计算公式或逐局结果。可从仓库根目录检查差异。

```sh
diff -u experiments/strata/incident/analyze_strata.py experiments/strata/analyze_strata.py
```

已在另一份独立导出的仓库中用原件覆盖工作副本，仅在内存中补上缺少的全局变量。原件校验全部原收据并算出与归档完全相同的汇总。复核时可在临时副本的 experiments/strata 下执行以下命令。

```sh
cp incident/analyze_strata.py analyze_strata.py
cat >verify_original.py <<'PY'
if __name__=="__main__":
    import sys
    sys.path.insert(0,'.')
    from design import PARENTS
    import analyze_strata as a
    a.PARENTS=PARENTS
    assert a.analyze()==a.load(a.ROOT/'summary.json')
    print('verified')
PY
python3 -ISB verify_original.py
```
