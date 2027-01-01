import json
for i,l in enumerate(json.load(open('history.json'))):
 print(i)
 for sign in [1,-1]:
  print(' '.join(''.join(str(v) for j,v in enumerate(l) if j//7 + sign*(j%7) ==d) for d in range(0 if sign==1 else -6,13 if sign==1 else 7)))
