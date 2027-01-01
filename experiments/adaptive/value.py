# A local linear value model on permutation-invariant inventory features.
# COEFFICIENTS is inserted at build time. No runtime training or I/O.
def forecast(lines,season):
    n = len(season)
    weights = COEFFICIENTS[n-2]
    data = []
    for v,(a,b) in enumerate(lines):
        f = season.count(v)/n
        data.append((v,a,b,f,1+2*f))
    memo = {}

    def future(w,c,s):
        key = tuple(w),tuple(c)
        if key in memo:
            return s+memo[key]
        load = [0.,0.,0.,0.]
        t = 0.
        for v,a,b,f,p in data:
            x,r = w[a],w[b]
            y = max(0,r-1)
            served = min(2,c[v])
            z = 16*served+4*min(x,3)+min(y,3)
            t += weights[z]+weights[48+z]*f
            t += weights[96+8*served+min(x+y,7)]
            t += p*(weights[128+x]+weights[136+r])
            if served==1:
                t += p*(weights[144+x]+weights[152+r])
            load[a] += p*(1+.4*(y<2))
            load[b] += p*(.25+.75*(x<2))
        for i,x in enumerate(w):
            t += weights[120+x]+weights[168+x]*load[i]*load[i]
        total = sum(w)
        for i in range(8):
            if total<=3*i:
                break
            t += weights[160+i]*(total-3*i)
        memo[key] = t
        return s+t
    return future
