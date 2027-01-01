"""用授权 V1 训练首帧对比 V0 和 V2。执行 python3 -B v2_bench.py。"""
import time
import json
import v0
import v2
from trace import games

frames = {r["index"]: r["frames"][0][0] for r in games("v1")}
rows = []
raw = {"v0": [], "v2": []}
for index in (0, 1, 6, 8, 41, 52, 70, 96):
    rgb = frames[index]
    row = {"index": index, "v0_ns": [], "v2_ns": []}
    for _ in range(3):
        for impl in (v0, v2):
            impl._PLAN.clear()
            start = time.perf_counter_ns()
            d, why = impl.decide(rgb)
            dt = time.perf_counter_ns() - start
            assert type(d) is int and 0 <= d <= 3 and isinstance(why, str) and why
            name = impl.__name__
            row[name + "_ns"].append(dt)
            row[name + "_result"] = [d, why]
            raw[name].append(dt)
    rows.append(row)
def median(samples):
    a = sorted(samples)
    return (a[11] + a[12]) / 2
m0, m2 = median(raw["v0"]), median(raw["v2"])
print(json.dumps(dict(samples=rows, median_v0_ns=m0, median_v2_ns=m2,
                      reduction_pct=round((1-m2/m0)*100,2)), ensure_ascii=False, indent=2))
