import time,json,itertools
start=time.process_time()
history=json.load(open('history.json'))
coords=[(j//7+j%7,j//7-j%7) for j in range(49)]
def ridge(height,width,peak,d):
 return [max(0,height-width*abs(x[d]-peak)) for x in coords]
def shapes(d):
 for h,w,p in itertools.product(range(3,7),range(1,4),range(3-6*d,10-6*d)):
  yield (h,w,p), ridge(h,w,p,d)
samples={tuple(t):[] for t in history}
alltabs=set()
for a,A in shapes(0):
 for b,B in shapes(1):
  t=tuple(min(9,x+y) for x,y in zip(A,B))
  alltabs.add(t)
  if t in samples:samples[t].append((a,b))
for i,tab in enumerate(history):print(i,samples[tuple(tab)])
print('unique',len(alltabs))
print('cpu_seconds',time.process_time()-start)
