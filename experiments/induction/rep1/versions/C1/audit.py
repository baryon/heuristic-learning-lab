from time import process_time
start=process_time()
import json,runpy
v=runpy.run_path("0/policy.py")
games=json.load(open("feedback.json"))['games']
for i in (0,1,2,8,12,13,14):
 g=games[i]
 seq=g['visible']
 sets=[v["possibilities"](dict(seq[:j])) for j in range(2,10)]
 print(i,[len(r) for r in sets])
 if len(sets[-1])==2:
  a,b=sets[-1]
  print('tables')
  for x in range(7):
   ar,br=a[7*x:7*x+7],b[7*x:7*x+7]
   print(x,ar,br,end=" incompatible ")
   for t in range(10):
    da,db=[abs(z-t) for z in ar],[abs(z-t) for z in br]
    ia=[y for y in range(7) if da[y]==min(da)]
    ib=[y for y in range(7) if db[y]==min(db)]
    if set(ia).isdisjoint(ib):
     print((t,ia,ib),end=" ")
   print()
print("cpu",process_time()-start)
