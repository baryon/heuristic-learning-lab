from time import process_time
start=process_time()
import json
history=json.load(open("history.json"))
coords=[(x+y,x-y+6) for x in range(7) for y in range(7)]
rules={(pos,h,w):tuple(max(0,h-w*abs(i-pos)) for i in range(13)) for pos in range(3,10) for h in range(3,7) for w in range(1,4)}
for i,row in enumerate(history):
 pairs=[]
 for k,p in rules.items():
  for l,q in rules.items():
   if all(min(9,p[s]+q[d])==z for (s,d),z in zip(coords,row)):
    pairs.append((k,(l[0]-6,*l[1:])))
 print(i,pairs)
print('cpu',process_time()-start)
