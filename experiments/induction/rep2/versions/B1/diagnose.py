import json,time,collections,statistics
start=time.process_time()
f=json.load(open("feedback.json"))['games']
h=json.load(open("history.json"))
p=[(m,k,c) for m in range(3,7) for k in range(1,4) for c in range(-3,4)]
def surface(ab):
 return bytes(min(9,max(0,ab[0]-ab[1]*abs(x+y-6-ab[2]))+max(0,ab[3]-ab[4]*abs(x-y-ab[5]))) for x in range(7) for y in range(7))
allpars = {surface(a+b):a+b for a in p for b in p}
print(len(allpars))
for g in f:
 g["pars"] = [p for t,p in allpars.items() if all(t[j]==z for j,z in g["visible"])]
for i,g in enumerate(f[:20]):
 errs=[(n+2,j,d[0][1][j],z) for n,d in enumerate(g['decisions'][:-1]) for j,z in g['visible'][n+2:n+3] if d[0][1][j]!=z]
 print(i,len(g['pars']),errs,allpars[bytes(g['decisions'][-1][0][1])], g['pars'][:10])
for name,gs in [('history',[{'pars':[allpars[bytes(t)]]} for t in h]),('all',f),('crop',[g for g in f if g['mode']=='stress'])]:
 print(name)
 for i in range(6):
  d=collections.Counter()
  for g in gs:
   for a in g['pars']: d[a[i]]+=1/len(g['pars'])
  print(i,[round(y,1) for x,y in sorted(d.items())])
 for i in range(3):
  d=collections.Counter()
  for g in gs:
   for a in g['pars']: d[a[i],a[i+3]]+=1/len(g['pars'])
  print(i)
  for x in sorted(set(p[i] for p in allpars.values())):
   print(' '.join('%4.1f'%d[x,y] for y in sorted(set(p[i] for p in allpars.values()))))
 print("expected uniform",sum(1/len(g['pars']) for g in gs))
print('cpu',time.process_time()-start)
