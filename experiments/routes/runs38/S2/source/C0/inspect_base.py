"""从指派目录运行 python3 -B 0/inspect_base.py。保留首版计划前的汇总分析。"""
import time
s=time.process_time()
import json,base64,collections
d=json.load(open('base.json'))
for v in ('stress','standard'):
 games=[g for g in d['games'] if g['variant']==v]
 print(v,len(games),collections.Counter(g['status'] for g in games),collections.Counter(g['score'] // 5 for g in games))
 for st in ('won','lost'):
  ctr=collections.Counter()
  for g in games:
   if g['status']!=st: continue
   for f,a,r in g['frames']:
    rgb=base64.b64decode(f)[::3]
    if not a: ctr['idle']+=1; continue
    y=(a-1)*20
    val=rgb[y+5:y+10].count(0xff)
    ctr['frame']+=1;ctr['low']+=val<=2
    ctr['block']+=rgb[y+10:y+15].count(0x3e)>val
    ctr['single']+=sum(rgb[i*20]!=0xf2 for i in range(4))==1
  print(st,ctr)
print('cpu',time.process_time()-s)
