def decide(rgb):
    def bar(y,x,n):
        i=y*69+x*3
        return n-rgb[i:i+3*n:3].count(53)
    def pixel(y,x):
        i=y*69+x*3
        return rgb[i:i+3]
    w=[bar(y,3,7) for y in (3,5,7,9)]
    sources={pixel(y,0):i for i,y in enumerate((3,5,7,9))}
    counts={pixel(y,12):bar(y,21,2) for y in (3,5,7,9,11)}
    best=(0,0,0,4+w.index(min(w)))
    for k,y in enumerate((13,15)):
        q=bar(y,6,3)
        gain=bar(y,10,7)+7*(counts[pixel(y,3)]==1)
        for j in (0,1):
            r=sources[pixel(y,18+3*j)]
            if w[r]>=q+j:
                best=max(best,(gain,-q-j,w[r],2*k+j))
    return best[-1], "优先今日高分订单，同分选耗水较少的渠道" if best[0] else "补最低水库"
