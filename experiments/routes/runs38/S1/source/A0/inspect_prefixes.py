# 首次内联人工检查命令的副本。只格式化现有基线，不做模拟。
import json,time,base64
start=time.process_time()
d=json.load(open('base.json'))
for kind in ['standard','stress']:
 for status in ['won','lost']:
  paths=[g for g in d['games'] if g['variant']==kind and g['status']==status]
  if not paths: continue
  print(kind,status,len(paths))
  for f,a,r in paths[0]['frames'][:10]:
   raw=base64.b64decode(f)
   print(a,[raw[i*60:i*60+12].count(242) for i in range(4)],[[raw[i*60+j:i*60+j+15].count(c) for i in range(4)] for j,c in [(15,255),(30,62),(45,96)]])
print(time.process_time()-start)
