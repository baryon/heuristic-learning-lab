def decide(rgb):
    def pixel(x,y):
        return rgb[3*(46*y+x)]
    rows=[[pixel(3+3*j,4+3*i) for j in range(6)] for i in range(6)]
    lines=rows+list(zip(*rows))
    marks=[pixel(23,4+3*i) for i in range(6)]+[pixel(26+3*j,1) for j in range(6)]
    color=next(pixel(5+3*i,25) for i in range(12) if pixel(5+3*i,28)==233)

    def cost(i):
        offset=6 if i<6 else 0
        locked=[x for j,x in enumerate(lines[i]) if marks[offset+j]!=242]
        rest=[x for j,x in enumerate(lines[i]) if marks[offset+j]==242]
        bad=len(locked)-locked.count(color)
        peak=max([rest.count(x) for x in rest]+[0])
        return bad,peak,-locked.count(color)

    i=min((i for i in range(12) if marks[i]==242),key=cost)
    return i,"优先减少已定交点的错色，再保留颜色集中的线位。"
