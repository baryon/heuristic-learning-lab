"""从分配目录执行 python3 -B 0/summary.py，仅统计基线成败和动作频次。"""
from time import process_time
start=process_time()
import json, collections
d=json.load(open('base.json'))
print({k:v for k,v in d.items() if k!='games'})
for v in ('standard','stress'):
 g=[x for x in d['games'] if x['variant']==v]
 print(v, len(g), collections.Counter(x['status'] for x in g))
 for status in ('lost','won'):
  subset=[x for x in g if x['status']==status]
  if subset: print(status, sum(x['score'] for x in subset)/len(subset),collections.Counter(action for x in subset for _,action,_ in x['frames']))
print(process_time()-start)
