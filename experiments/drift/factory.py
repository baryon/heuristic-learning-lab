"""An independent machine per step. Couple potential outcomes across rates."""
from random import Random

N = 128
LENGTH = 540
WIDTH = 96
TOOLS = "01234"
LOW,HIGH,OTHER = 2,46,12
KINDS = ("low","high","rise","fall","pulse")
ARMS = ("auto","usual")


def draw(seed):
    rng = Random(seed)
    start,back = rng.randint(135,185),rng.randint(345,395)
    items = [(rng.choice(TOOLS),rng.choice("AB"),rng.randrange(100)) for _ in range(LENGTH)]
    return start,back,items


def fault(old,number,rate):
    # Each specific alternative has exactly the same positive outcomes in both worlds.
    if number<4*OTHER:
        return TOOLS.replace(old,"")[number//OTHER]
    return old if number<4*OTHER+rate else ""


def machines(seed):
    start,back,items = draw(seed)
    paths = {k:[] for k in KINDS}
    for i,(old,mark,z) in enumerate(items,1):
        high = (False,True,i>=start,i<start,start<=i<back)
        for name,on in zip(KINDS,high,strict=True):
            rate = HIGH if on else LOW
            paths[name].append((old,mark,fault(old,z,rate),rate))
    return start,back,paths
