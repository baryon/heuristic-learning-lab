from time import process_time
start=process_time()
import json,runpy
v=runpy.run_path("0/policy.py")
games=json.load(open("feedback.json"))['games']
for i,g in enumerate(games):
 seq=g['visible']
 states=v["possibilities"](dict(seq))
 if len(states)<2: continue
 conflicts=[]
 for x in range(7):
  for t in range(10):
   sets=[]
   for row in states:
    d=[abs(t-z) for z in row[x*7:x*7+7]]
    sets.append({y for y in range(7) if d[y]==min(d)})
   if not set.intersection(*sets):
    conflicts.append((x,t,sets))
 print(i,len(states),len(conflicts),len(set(x for x,t,s in conflicts)),conflicts[:1])
print("cpu",process_time()-start)
