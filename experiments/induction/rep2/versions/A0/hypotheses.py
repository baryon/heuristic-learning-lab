import json,itertools,time
start=time.process_time()
L=json.load(open('history.json'))
def peaks(sign):
 for h,b,c in itertools.product(range(3,7),range(1,4),range(-3,4)):
  yield (h,b,c+(6 if sign>0 else 0)),[max(0,h-b*abs(j//7+sign*(j%7)-c-(6 if sign>0 else 0))) for j in range(49)]
T={tuple(l):[] for l in L}
n=0
for (p,f),(q,g) in itertools.product(peaks(1),peaks(-1)):
 t=tuple(min(9,i+j) for i,j in zip(f,g))
 if t in T:T[t].append((p,q))
 n+=1
print(n,len(T))
for i,l in enumerate(L):print(i,T[tuple(l)])
print(time.process_time()-start)
