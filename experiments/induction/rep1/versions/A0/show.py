import json
for i,table in enumerate(json.load(open('history.json'))):
 print(i)
 for x in range(13):
  line = ''.join(str(table[7*x+y]) for y in range(7)) if x<7 else ' '*7
  print(line,' '.join(str(table[7*((x+y)//2) + (x-y)//2]) if 0<=x+y<=12 and (x+y)%2==0 and 0<=x-y<=12 else ' ' for y in range(-6,7)))
