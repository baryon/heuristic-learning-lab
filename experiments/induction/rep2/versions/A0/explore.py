import json
from itertools import product
L=json.load(open('history.json'))
for i,t in enumerate(L):
 for k in (1,-1):
  p=[min(z for j,z in enumerate(t) if j//7+k*(j%7)==x) for x in range(0 if k==1 else -6,13 if k==1 else 7)]
  print(i,k,p)
