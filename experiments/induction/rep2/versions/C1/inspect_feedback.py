import json, re, time, collections,sys
tic=time.process_time()
sys.path.insert(0,'0')
import policy
records=json.load(open('feedback.json'))['games']
def params(t):
    for i,a in enumerate(policy._plus):
        if any(u>z for u,z in zip(a,t)):continue
        for j,b in enumerate(policy._minus):
            if all(min(9,u+v)==z for u,v,z in zip(a,b,t)):
                return (3+i//12,3+(i//3)%4,1+i%3,-3+j//12,3+(j//3)%4,1+j%3)
counts=collections.Counter()
for gi,g in enumerate(records):
    v=g['visible']
    f=lambda d: int(re.search(r'[0-9]+',d[1])[0])
    sizes=[f(d) for d in g['decisions']]
    counts[sizes[-1]]+=1
    print(gi,g['mode'],sizes,params(g['decisions'][-1][0][1]))
    errors=[]
    for j,d in enumerate(g['decisions'][:7]):
        i,z=v[2+j]
        p=d[0][1][i]
        if p!=z:
            errors.append((j+2,i,p,z))
    if errors:print(' errors on k+1 (k,pos,pred,val)',errors)
    if any(e[0]>=7 for e in errors):
        k=errors[-1][0]
        print(' inspect',v, 'late',k,'possibilities')
        print([(params(t),t[v[k][0]]) for t in policy._candidates(v[:k])])
print(counts)
print(time.process_time()-tic)
