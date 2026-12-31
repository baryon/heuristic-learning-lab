"""枚举与分支决策。"""
from functools import lru_cache
from itertools import permutations
from math import log

FIXED = ("33401320", "44310231")
# P[s][a] 是柜序 s 下工具 a 的位置。P[i] 兼用作未知排列的表。
P = tuple(permutations(range(5)))
Ix = {p:i for i,p in enumerate(P)}
T = tuple(tuple(Ix[tuple(q.index(x) for x in p)] for p in P) for q in P)
K = tuple(T[Ix[p]] for p in ((0,1,2,3,4),(1,0,2,3,4),(2,0,1,3,4)))
ROOT = tuple((i,j,0) for i in range(120) for j in range(120))


# 每个三元组保存位置 3、4 的规则编号及当前柜序编号。
def move(group, r, d):
    if d == 7:
        return tuple((i,j,0) for i,j,s in group)
    if r < 3:
        t = K[r]
        return tuple((i,j,t[s]) for i,j,s in group)
    if r == 3:
        return tuple((i,j,T[i][s]) for i,j,s in group)
    return tuple((i,j,T[j][s]) for i,j,s in group)


@lru_cache(maxsize=32)
def compatible(h):
    if not h:
        return ROOT
    a,r = h[-1]
    return move((x for x in compatible(h[:-1]) if P[x[2]][a] == r), r, len(h)-1)


def groups(g,a):
    bins = ([],[],[],[],[])
    for x in g:
        bins[P[x[2]][a]].append(x)
    return bins


# 按理想的五叉树估计后续取件总数。重置后的第一步读数固定。
@lru_cache(maxsize=2048)
def lb(n,d):
    if n<2: return 0
    if d>=16: return n
    cap=1
    depth=0
    while cap*5<=n:
        cap*=5
        depth+=1
    return n*depth + n-cap+(n-cap+3)//4 + (n if d==8 else 0)


# 按估计成本、读数分布和编号排序。无法改进当前最佳估计时剪枝。
def search(g,d,left,cut):
    n=len(g)
    if n<=1: return 0,None
    if d>=16: return n,None
    lower=lb(n,d)
    if left==0: return lower,None
    opts=[]
    for a in range(5):
        bins=groups(g,a)
        sizes=[len(v) for v in bins if v]
        if len(sizes)==1:
            r=P[g[0][2]][a]
            if r<3: continue
        est=n+sum(lb(m,d+1) for m in sizes)
        if est<cut:
            ent=sum(m*log(m) for m in sizes)
            opts.append((est,ent,a,bins))
    pick=None
    for est,ent,a,bins in sorted(opts):
        if est>=cut: continue
        if left>1:
            for r,x in sorted(enumerate(bins),key=lambda t:-len(t[1])):
                if len(x)<2: continue
                est-=lb(len(x),d+1)
                est+=search(move(x,r,d),d+1,left-1,cut-est)[0]
                if est>=cut: break
        if est<cut:
            pick=a
            cut=est
            if est==lower:break
    return cut,pick


def score(g,d):
    if d==0:return 3
    if d==1:return 1
    return search(g,d,min(4,16-d),999999)[1]


def decide(history):
    g=compatible(history)
    if len(g)==1:
        i,j,_=g[0]
        return ''.join(map(str,P[i]+P[j]))
    if not g or len(history)>=16:
        return None
    return score(g,len(history))

