"""Post hoc distinguishing power of an eight-step developer probe."""
from itertools import product
from math import comb

TOOLS = "01234"


def order(history,cap):
    # All used tools precede all unused tools. Python sort is stable for unused ties.
    return sorted(TOOLS,key=lambda t:(-min(cap,history.count(t)),-history.rfind(t)))


def count():
    totals = {3:0,4:0}
    for x in product(TOOLS,repeat=7):
        history = "".join(x)
        full = order(history,7)
        for c in totals:
            capped = order(history,c)
            # A capped ordering cannot differ before two counts reach c+1 and c.
            # Thus for c>=3 only the last read can differ in an eight-step probe.
            totals[c] += sum(a!=b for a,b in zip(full,capped,strict=True))
    return totals


def reading(tape,cap):
    return "".join(str(order(tape[:i],cap).index(x)) for i,x in enumerate(tape))


def audit():
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).resolve().parent))
    from runner import inputs,read,ROLES,SIZE,result
    from stages import evidence,feedback
    cases,orders = inputs()
    phases = [result(f"phase{j}") for j in range(2)]
    for cap in (3,4,5):
        def differs(t):
            return read(t,"N2")!=reading(t,cap)
        print("cap",cap,"orders",sum(map(differs,orders["N2"])))
        for r in ROLES:
            labs = [t for i in range(SIZE) for t,_ in cases[i,"N2",r+"1"]]
            batches = [sum(differs(p[f"{i}-N2-{r}1"]["test"]) for p in phases) for i in range(SIZE)]
            print(r,"history",sum(differs(t) for t,y in evidence(r)),
                  "developer",sum(differs(x["tape"]) for x in feedback(r)),
                  "lab",sum(map(differs,labs)),"runtime by batch",batches)


if __name__=="__main__":
    totals = count()
    assert totals[3]==5*4*comb(6,4)*2 and totals[4]==0
    for cap,n in totals.items():
        print("cap",cap,n,"of",5**8,"probability",n/5**8)
    for cap in (3,4,5):
        x = "0"*(cap+1)+"1"*cap
        print("first possible length",2*cap+2,"probe",x+"0",
              "uncapped",order(x,len(x)).index("0"),"capped",order(x,cap).index("0"))
    audit()
