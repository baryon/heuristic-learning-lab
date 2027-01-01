import time
start=time.process_time()
import json,base64,collections
data=json.load(open('feedback0.json'))
def frame(s):
 rgb=base64.b64decode(s)
 state=tuple(rgb[i:i+12].count(b"\xf2\x5f\x5c") for i in range(0,240,60))
 values=(0,)+tuple(rgb[i+15:i+30].count(b"\xff\xd1\x66") for i in range(0,240,60))
 score=rgb[300:].count(b"\x61\xd9\x95")
 return state,values,score
def summary(variant):
 margin,regret,miss=map(lambda _:collections.Counter(),range(3))
 best_wins=0
 for game in data['games']:
  if game['variant']!=variant: continue
  score=game['score']
  margin[score-76]+=1
  cache={}
  seq=[(frame(s),a) for s,a,r in game['frames']]
  def best(i,state):
   if i==len(seq): return 0
   key=(i,state)
   if key not in cache:
    v=seq[i][0][1]
    cache[key]=max(v[a]+best(i+1,tuple(j if a==j else max(0,t-1) for j,t in enumerate(state,1))) for a in range(5) if not a or not state[a-1])
   return cache[key]
  room=[s+best(i,state) for i,((state,v,s),a) in enumerate(seq)]
  best_wins+=room[0]>=76
  regret[room[0]-score]+=1
  for n,(x,y) in enumerate(zip(room,room[1:]+[score])):
   if x>=76 and y<76: miss[20-n]+=1
 print(variant,'margin',margin,'regret',regret,'attainable',best_wins,'lost with remaining',miss)
for v in ['stress','standard']: summary(v)
print(time.process_time()-start)
