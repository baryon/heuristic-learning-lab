"""T13 exact finite-population baselines using relative positions."""
from itertools import permutations, product

ITEMS = tuple(range(5))
PERMS = tuple(permutations(ITEMS))
CODES = tuple("".join(map(str,p)) for p in PERMS)
FIXED = tuple(a+b for a in CODES for b in CODES)
OLD = "3012440123"


def static(t,code):
    box = "01234"
    out = ""
    for x in t:
        i = box.index(x)
        out += str(i)
        if i < 3:
            box = x+box[:i]+box[i+1:]
        else:
            off = 5*(i-3)
            box = "".join(box[int(c)] for c in code[off:off+5])
    return out


def compatible(rows,choices=FIXED):
    for tape,slots in rows:
        choices = [c for c in choices if static(tape,c)==slots]
        if not choices:
            break
    return choices


def moved(i,j):
    p = list(ITEMS)
    p.insert(j,p.pop(i))
    return tuple(p)


def transitions():
    # rel[x] = position in the predictor of the tool in true position x.
    ids = {p:2*i for i,p in enumerate(PERMS)}
    inverse = [tuple(p.index(j) for j in ITEMS) for p in PERMS]
    states = []
    for rel,prev in product(PERMS,(0,1)):
        steps = []
        for actual,guess in enumerate(rel):
            deep = actual>=3
            after = moved(actual,prev*deep)
            by_tool = tuple(rel[i] for i in after)
            if guess<3:
                order = moved(guess,0)
                invs = [tuple(order.index(k) for k in ITEMS)]
            else:
                invs = inverse
            successors = [ids[tuple(inv[v] for v in by_tool)]+deep for inv in invs]
            steps.append((max(0,guess-2),actual==guess,successors))
        states.append(steps)
    return states


def total(rule,steps,n):
    # Each actual position picks one of five next tools. Paths have equal weight.
    # Keep separate counts of all paths and paths that are still entirely right.
    live = {0:(1,1)}
    slots = 0
    for _ in range(n):
        slots *= 5
        new = {}
        for s,(count,full) in live.items():
            for index,hit,targets in steps[s]:
                t = targets[rule[index]]
                a,b = new.get(t,(0,0))
                if hit:
                    slots += count
                    b += full
                new[t] = (a+count,b)
        live = new
    return sum(b for a,b in live.values()),slots


def bounds(n=7):
    steps = transitions()
    scores = {CODES[i]+CODES[j]:total((0,i,j),steps,n)
              for i,j in product(range(120),repeat=2)}
    result = {}
    for k,metric in enumerate(("complete","hits")):
        best = max(v[k] for v in scores.values())
        result[metric] = dict(count=best,rules=[c for c,v in scores.items() if v[k]==best])
    return result


if __name__ == "__main__":
    print(bounds())
