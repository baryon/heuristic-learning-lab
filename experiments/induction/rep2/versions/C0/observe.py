import itertools, json, time
tic=time.process_time()
hist=json.load(open('history.json'))
pts=list(itertools.product(range(7),repeat=2))
def line(h,s,k):return max(0,h-s*abs(k))
A={(p,h,s):[line(h,s,x+y-p) for x,y in pts] for p,h,s in itertools.product(range(1,12),range(3,7),range(1,4))}
B={(q,h,s):[line(h,s,x-y-q) for x,y in pts] for q,h,s in itertools.product(range(-5,6),range(3,7),range(1,4))}
for n,z in enumerate(hist):
 def valid(t):return all(m<=v for m,v in zip(t,z))
 a={k:t for k,t in A.items() if valid(t)}
 b={k:t for k,t in B.items() if valid(t)}
 best=None
 for u,w in itertools.product(a,b):
  s=[min(9,x+y) for x,y in zip(a[u],b[w])]
  if not valid(s):continue
  result=(sum(c>l for c,l in zip(z,s)),u,w,s)
  if best is None or result<best:best=result
 if best is None: print(n,'NONE'); continue
 nbad,u,w,s=best
 print(n,nbad,u,w)
 if nbad:
  print(' '.join(''.join(str(z[j]) if z[j]!=s[j] else '.' for j in range(i,i+7)) for i in range(0,49,7)))
  print(' '.join(''.join(str(z[j]-s[j]) if z[j]!=s[j] else '.' for j in range(i,i+7)) for i in range(0,49,7)))
print('sec',time.process_time()-tic)
