from pathlib import Path

root = Path(__file__).resolve().parents[1]
EXACT = """def terminal_masks(w,c,score,lines,peak):
    # Equal-mass last-day order codes. A set bit means that one such
    # order suffices given the penultimate order and a legal route.
    all_bits = (1<<63)-1
    if score>=81:
        return [all_bits]*45
    if score<53:
        return [0]*45

    def finish(b,h,points):
        need = 81-points
        if need<=0:
            return all_bits
        if need>14:
            return 0
        result = 0
        for i,(p,q) in enumerate(lines):
            m = min(3,max(b[p],b[q]-1))
            if not m:
                continue
            threshold = need-2-7*(h[i]==1)
            part = 0
            for volume in range(1,m+1):
                low = max(0,threshold-volume)
                if low<3:
                    part |= (8-(1<<low))<<(3*(volume-1))
            result |= part<<(9*i)
            if i==peak:
                result |= part<<45 | part<<54
        return result

    fill = 0
    if score>=67:
        for i in range(4):
            b = w.copy()
            b[i] = min(7,b[i]+1)
            fill |= finish(b,c,score)
    masks = [fill]*45
    for i,(p,q) in enumerate(lines):
        h = c.copy()
        h[i] += 1
        for cost in range(1,4):
            for lake,amount in ((p,cost),(q,cost+1)):
                if w[lake]<amount:
                    continue
                b = w.copy()
                b[lake] -= amount
                base = score+2+cost+7*(c[i]==1)
                for premium in range(3):
                    masks[9*i+3*(cost-1)+premium] |= finish(b,h,base+premium)
    return masks


def four_days(w,c,score,lines,today,tomorrow,season):
    mult = [3 if i//9==season[0] else 1 for i in range(45)]
    pairs = [(i,j,mult[i]*mult[j]*(1 if i==j else 2))
             for i in range(45) for j in range(i+1)]
    cache = {}
    totals = {}
    for a,b,h,g in choices(w,c,today,lines):
        # Tomorrow's choice may depend on the penultimate pair but
        # must be fixed before seeing either order of the final day.
        options = []
        for _,z,d,k in choices(b,h,tomorrow,lines):
            key = tuple(z),tuple(d),score+g+k
            if key not in cache:
                cache[key] = terminal_masks(z,d,score+g+k,lines,season[1])
            options.append(cache[key])
        numer = 0
        for i,j,weight in pairs:
            count = max((m[i]|m[j]).bit_count() for m in options)
            numer += weight*count*(126-count)
        totals[a] = numer
    best = max(totals.values())
    return {a for a,t in totals.items() if t==best}"""


def transform(text):
    old = "    elif n==2:\n        e=endgame"
    new = """    elif n==2:
        winners=four_days(w,c,score,lines,today,tomorrow,season)
        if len(winners)==1:
            return next(iter(winners)),"按订单揭示顺序求最后四天过线概率"
        e=endgame"""
    assert text.count(old)==1
    text = text.replace(old,new)
    loop = "    for action,b,h,g in choices(w,c,today,lines):"
    assert text.count(loop)==1
    return text.replace(loop,loop+"\n        if n==2 and action not in winners:\n            continue")+ "\n\n"+EXACT+"\n"


if __name__=="__main__":
    p = root/"v3/policy.py"
    src = transform((root/"v2/policy.py").read_text())
    if not p.exists():
        p.write_text(src)
    assert p.read_text()==src
