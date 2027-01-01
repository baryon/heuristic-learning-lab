"""仅作基线分布统计。"""
import json
import time
start = time.process_time()
with open('base.json') as f:
    data = json.load(f)
for variant, (wins, total) in data["by"].items():
    scores = [g["score"] for g in data["games"] if g["variant"] == variant]
    print(variant, len(scores), wins, total / len(scores), sum(65 <= s < 75 for s in scores))
print("cpu",time.process_time()-start)
