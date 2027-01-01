"""当四、五拍每拍至多有两机与策略相关，降阶求积的积分差必须为零。"""
from collections import Counter
import time
import policy as p

def project(s, dims):
    counts=Counter()
    for x,w in p._draws(s):
        counts[tuple(t if j in dims else 0 for j,t in enumerate(x))]+=w
    return counts.items()

c=(1,0,2,2)
for s in (False,True):
    q=p._rule(s)
    for n in (6,10,20):
        old,new=p._reveal(c,n,s,({},{},{},{}))
        approx=sum((b-a)*w for a,b,w in zip(old,new,[u*v for x,u in q for y,v in q]))/10000
        exact=0
        for x,wx in project(s,(2,)):
            for y,wy in project(s,(1,2)):
                paths=[(x[a]+y[b],e) for a,d in p._moves(c) for b,e in p._moves(d)]
                low=max(r+p._tail(n-5,e,s) for r,e in paths)
                high=sum(w*max(r+z[j]+p._tail(n-6,f,s)
                         for r,e in paths for j,f in p._moves(e))
                         for z,w in p._draws(s))/2500
                exact+=wx*wy*(high-low)/2500**2
        assert abs(exact-approx)<1e-8
print("OK CPU",time.process_time())
