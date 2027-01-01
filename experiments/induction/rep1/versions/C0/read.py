import json
for i,t in enumerate(json.load(open("history.json"))):
 print(i)
 for s in range(13):
  print(s,*[t[7*((s+d)//2)+((s-d)//2)] if abs(d)<= min(s,12-s) and (s-d)%2==0 else " " for d in range(-6,7)])
