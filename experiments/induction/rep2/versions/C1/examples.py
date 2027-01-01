# 留存查看训练前缀分歧行的脚本，运行于版本 1 计划前。
import sys,json
sys.path.insert(0,'0')
import policy
for gi in [5,10,21,25]:
 v=json.load(open('feedback.json'))['games'][gi]['visible']
 print(gi)
 candidates=list(policy._candidates(v[:8]))
 for x in range(7):
  a,b=(t[7*x:7*x+7] for t in candidates)
  def opts(row,t):
   d=[abs(k-t) for k in row]
   return [i for i,v in enumerate(d) if v==min(d)]
  print(x,a,b,[(t,opts(a,t),opts(b,t)) for t in range(10) if set(opts(a,t)).isdisjoint(opts(b,t))])
