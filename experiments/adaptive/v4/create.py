from pathlib import Path

root = Path(__file__).resolve().parents[1]
TAIL = """def two_day_probability(w,c,points,lines,peak):
    if points>=81:
        return 1.
    if points<53:
        return 0.
    masks = terminal_masks(w,c,points,lines,peak)
    mass = {}
    for i,m in enumerate(masks):
        mass[m] = mass.get(m,0)+(3 if i//9==peak else 1)
    failure = 0
    values = list(mass.items())
    for i,(m,count) in enumerate(values):
        failure += count*count*(63-m.bit_count())**2
        for other,n in values[:i]:
            failure += 2*count*n*(63-(m|other).bit_count())**2
    return 1-failure/(63**4)


def preview_end(estimate,lines,peak):
    cache = {}
    def value(w,c,points):
        key = tuple(w),tuple(min(2,x) for x in c),points
        if key not in cache:
            prob = two_day_probability(w,c,points,lines,peak)
            cache[key] = estimate(w,c,points)+300*prob
        return cache[key]
    return value"""


def transform(text):
    old = "    if n==2:\n        return lambda g:e(w,c,s+g)"
    new = "    if n in (2,3):\n        return lambda g:e(w,c,s+g)"
    line = "        e=forecast(lines,season[1:])"
    assert text.count(old)==1 and text.count(line)==1
    return text.replace(old,new).replace(line,line+"\n        if n==3:\n            e=preview_end(e,lines,season[-1])")+"\n\n"+TAIL+"\n"


if __name__=="__main__":
    p = root/"v4/policy.py"
    src = transform((root/"v3/policy.py").read_text())
    if not p.exists():
        p.write_text(src)
    assert p.read_text()==src
