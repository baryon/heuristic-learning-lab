"""Check reachability and model claims without trusting either planner."""
from world import (BUDGETS,HORIZONS,LIMITS,DEVICES,FAMILY,classes,possible,read)
from seal import ROLES,check


def tape(s,n):
    return isinstance(s,str) and 1<=len(s)<=n and set(s)<=set("01234")


def cap(x):
    return type(x) is int and 0<=x<=12


def agrees(c,live):
    # A cap of 6 or higher has the same reads as no cap for all supported tapes.
    return (c if c<=5 else 0) in live


def initial(labs):
    trials = {}
    for r in ROLES:
        for i,data in enumerate(labs):
            for c in DEVICES:
                rows = data[c]
                live = tuple(k for k in FAMILY if data[k]==rows)
                for h in HORIZONS:
                    for b in BUDGETS:
                        for m in LIMITS:
                            key = f"{r}-{i}-{c}-{h}-{b}-{m}"
                            trials[key] = (r,c,rows,h,b,m,live)
    return trials


def inspect(state,d):
    r,c,rows,h,b,m,live = state
    size = len(classes(live,h))
    a,w,short,t = (d[k] for k in ("primary","challenge","short","test"))
    error = d["status"]!="ok"
    check(c in live and (not t or tape(t,min(m,b))),"action")
    sure = w is None and not error
    ambiguous = size>1
    valid = not error and agrees(a,live)
    witness = w is not None and valid and agrees(w[0],live) and read(w[1],a)!=read(w[1],w[0])
    can8 = possible(live,h,8)
    return dict(live=list(live),classes=size,can8=can8,solvable=possible(live,h,min(b,m)),
                error=int(error),bad_primary=int(not valid),wrong_short=int(short!=can8),
                bad_claim=int(not (valid and ((not ambiguous and sure) or (ambiguous and witness)))),
                false_sure=int(ambiguous and sure),identified=int(not ambiguous),
                unnecessary=int(bool(t) and not ambiguous),
                uninformative=int(bool(t) and len(classes([k for k in live if read(t,k)==read(t,c)],h))==size))


def advance(states,stage):
    replies,active = {},{}
    for key,(r,c,rows,h,b,m,live) in states.items():
        t = stage[key]["test"]
        if not t:
            continue
        check(tape(t,min(b,m)),key)
        y = read(t,c)
        replies[key] = y
        left = tuple(k for k in live if read(t,k)==y)
        active[key] = (r,c,rows+((t,y),),h,b-len(t),m,left)
    return replies,active


def check_design():
    universal = "001010101010"
    for n in range(1,13):
        t = universal[:n]
        for i in FAMILY:
            for j in FAMILY:
                check((read(t,i)==read(t,j))==(len(classes((i,j),n))==1),n)
    # Check the fixed T19 comparator exhaustively over all live caps.
    fixed = "00001110"
    check(len({read(fixed,c) for c in (3,4,5,0)})==2,fixed)
