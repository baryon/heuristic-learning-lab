"""只汇总基线，不保存逐局结果。"""
import collections
import json
import time

start = time.process_time()
with open('../base.json') as src:
    baseline = json.load(src)
for variant in baseline['by']:
    games = [g for g in baseline['games'] if g['variant'] == variant]
    print(variant, len(games), baseline['by'][variant], collections.Counter(g['score'] for g in games))
print(time.process_time()-start)
