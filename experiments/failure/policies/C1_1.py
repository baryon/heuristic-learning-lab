from functools import lru_cache

previous = None
remaining = 200

def build(p):
    q = (1-p)/2
    cur = [0.0]*63 + [1.0]
    table = [cur]
    for _ in range(200):
        nxt = cur.copy()
        for x,l,d,r,u in active:
            a,b,c,e = cur[l],cur[d],cur[r],cur[u]
            h = p*(a if a>c else c) + q*(b+e)
            v = p*(b if b>e else e) + q*(a+c)
            nxt[x] = h if h>v else v
        table.append(nxt)
        cur = nxt
    return p,q,table

def decide(rgb):
    global previous,remaining,edges,active,models,weights
    pos = rgb[::3].index(80)
    if previous is None:
        edges = {}
        for i in range(63):
            if rgb[3*i] != 237:
                edges[i] = (i-1 if i%8 else i, i+8 if i<56 else i,
                            i+1 if i%8<7 else i, i-8 if i>=8 else i)
        active = [(i,*e) for i,e in edges.items()]
        models = [build(.46+.025*j) for j in range(-3,4)]
        weights = [1,9,40,65,40,9,1]
    else:
        x,a = previous
        e = edges[x]
        direct = e[a] == pos
        side = (e[a-1] == pos) + (e[(a+1)%4] == pos)
        w = [z*(direct*p + side*q) for z,(p,q,t) in zip(weights,models)]
        total = sum(w)
        weights = [z/total for z in w]

    horizon = min(remaining,4)

    @lru_cache(None)
    def value(x,i,j,k):
        if x != 63 and x not in edges:
            return 0.
        depth = i+j+k
        if depth == horizon or x == 63:
            return sum(w*p**i*q**j*(p+q)**k*t[remaining-depth][x]
                       for w,(p,q,t) in zip(weights,models))
        return max(actions(x,i,j,k))

    def actions(x,i,j,k):
        e = edges[x]
        scores = []
        for a,y in enumerate(e):
            l,r = e[a-1], e[(a+1)%4]
            if y == l or y == r:
                other = r if y == l else l
                s = value(y,i,j,k+1) + value(other,i,j+1,k)
            else:
                s = value(y,i+1,j,k)+value(l,i,j+1,k)+value(r,i,j+1,k)
            scores.append(s)
        return scores

    scores = actions(pos,0,0,0)
    a = scores.index(max(scores))
    value.cache_clear()
    previous = pos,a
    remaining -= 1
    return a,'综合历史滑移和本局观测，选择限步内到达概率最高的方向'
