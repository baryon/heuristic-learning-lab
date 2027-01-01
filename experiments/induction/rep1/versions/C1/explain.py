from time import process_time
start=process_time()
import json,runpy
v=runpy.run_path("0/policy.py")
games=json.load(open("feedback.json"))['games']
for i in [38,59,65,66,74]:
 g=games[i]
 seq=g['visible']
 print(i,seq,[(j,s,g["decisions"][k][0][1][j])for k,(j,s) in enumerate(seq[2:])])
 states=v["possibilities"](dict(seq))
 for x in range(7):
  sets=[]
  for t in range(10):
   opt=[]
   for row in states:
    d=[abs(t-z) for z in row[x*7:x*7+7]]
    opt.append([y for y in range(7) if d[y]==min(d)])
   if not set(opt[0]).intersection(opt[1]):
    sets.append((t,opt))
  print(x,sets)
print("cpu",process_time()-start)
