import random
from time import process_time
start=process_time()
rng=random.Random(2027)
coords=[(x+y,x-y+6) for x in range(7) for y in range(7)]
rules=[tuple(max(0,h-w*abs(i-pos)) for i in range(13)) for pos in range(3,10) for h in range(3,7) for w in range(1,4)]
tables=[bytes(min(9,a[s]+b[d]) for s,d in coords) for a in rules for b in rules]
print("candidate count and unique",len(tables),len(set(tables)))
for pressure in (False,True):
 weights=[int(abs(i//7-3)<=1 and abs(i%7-3)<=1) if pressure else (4-abs(i//7-3))*(4-abs(i%7-3)) for i in range(49)]
 n=500
 correct=0
 single=0
 sizes=[]
 for _ in range(n):
  true=rng.choice(tables)
  init=rng.choices(range(49),weights=weights,k=1)
  w=weights.copy();w[init[0]]=0
  init+=rng.choices(range(49),weights=w,k=1)
  seen=init+rng.sample([i for i in range(49) if i not in init],7)
  poss=tables
  for j in seen:
   poss=[row for row in poss if row[j]==true[j]]
  sizes.append(len(poss))
  correct+=1/len(poss)
  single+=len(poss)==1
 print(pressure,'unique',single/n,'expected',correct/n,'median',sorted(sizes)[n//2],'max',max(sizes))
print('cpu',process_time()-start)
