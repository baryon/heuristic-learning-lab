"""Independent label-symmetry enumeration, without memoizing by frequency."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from frequency import different


def direct(cap,n):
    # Renaming tools cannot change whether positions differ. Unused tools come
    # after used tools, with identical order in both cabinets. After a first use,
    # the tool's initial slot no longer matters. Enumerate labels in order of
    # first appearance, weighting each new label by the number still unused.
    counts = [0]*5

    def count(full,limited,left):
        ways = 0
        used = len(full)
        for x in range(min(5,used+1)):
            if x<used and full.index(x)!=limited.index(x):
                ways += 5**(left-1)
            elif left>1:
                def move(order,limit):
                    others = [y for y in order if y!=x]
                    j = sum(counts[y]>counts[x] for y in others) if counts[x]<limit else 0
                    others.insert(j,x)
                    return others
                counts[x] += 1
                ways += (5-used if x==used else 1)*count(move(full,n),move(limited,cap),left-1)
                counts[x] -= 1
        return ways

    return count([],[],n)


if __name__=="__main__":
    for c in (3,4,5):
        value = direct(c,12)
        assert value==different(c,12)
        print(c,value)
