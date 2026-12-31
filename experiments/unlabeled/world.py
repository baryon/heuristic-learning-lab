"""T15 independent unlabelled settings and common random numbers."""
from random import Random

KNOWN = ("standard","inset","exchange","even","repeat","item","pair")
HIDDEN = ("odd","three","repeat3","after4","triple","third","swap4")
KINDS = KNOWN+HIDDEN
N = 128
ORDERS = 64
TOOLS = "01234"


def observe(tape,kind):
    p = TOOLS
    last = -1
    run = 0
    readings = ""
    for n,x in enumerate(tape,1):
        i = p.index(x)
        readings += str(i)
        run = (run+1) if i>=3 else 0
        stay = ((kind=="repeat" and last==i==4) or (kind=="repeat3" and last==i==3))
        swap = kind=="exchange" or (kind=="swap4" and last==4)
        second = (kind=="inset" or (kind=="even" and n%2==0)
                  or (kind=="odd" and n%2==1) or (kind=="item" and x=="2")
                  or (kind=="three" and x=="3") or (kind=="pair" and run>=2)
                  or (kind=="after4" and last==4) or (kind=="triple" and run>=3))
        if i>=3 and swap:
            p = x+p[1:i]+p[0]+p[i+1:]
        elif i>=3 and kind=="third":
            p = p[:2]+x+p[2:i]+p[i+1:]
        elif i>=3 and second:
            p = p[0]+x+p[1:i]+p[i+1:]
        elif not stay:
            p = x+p[:i]+p[i+1:]
        last = i
    return readings


def sample(seed):
    rng = Random(seed)
    def draw(n):
        return "".join(rng.choices(TOOLS,k=n))
    return draw(7),draw(8),[draw(12) for _ in range(ORDERS)]
