"""Counts of distinct possible observations, independent of predictions."""
import collections,itertools,time
start=time.process_time()
pars=list(itertools.product(range(-3,4),range(3,7),range(1,4)))
for order in ((24,16,17,18,23,25,30,31,32),(19,6,27,12,38,0,24,17,23)):
    seen=collections.Counter()
    for (a,h,r),(b,k,s) in itertools.product(pars,repeat=2):
        key=[]
        for j in order:
            x,y=divmod(j,7)
            key.append(min(9,max(0,h-r*abs(x+y-6-a))+max(0,k-s*abs(x-y-b))))
        seen[tuple(key)]+=1
    print(order,len(seen),sum(seen.values()),max(seen.values()),sum(v==1 for v in seen.values()))
print('cpu',time.process_time()-start)
