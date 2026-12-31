"""Post hoc finite decision tree check of the confirmation/cost frontier."""
from functools import cache
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from mechanism import SETTINGS,TOOLS,BUDGETS


@cache
def best(live,n):
    """Maximize identified settings, breaking ties by total probes over all settings."""
    if len(live)==1 or n==0:
        return int(len(live)==1),0
    candidates = [(0,0)]
    for x in TOOLS:
        yes = tuple(s for s in live if x in s)
        no = tuple(s for s in live if x not in s)
        if not yes or not no:
            continue
        a,u = best(yes,n-1)
        b,v = best(no,n-1)
        candidates.append((a+b,len(live)+u+v))
    return max(candidates,key=lambda z:(z[0],-z[1]))


if __name__=="__main__":
    for budget in BUDGETS:
        solved,cost = best(SETTINGS,budget//12)
        print(budget,"maximum confirmed",solved,"minimum total reads",cost*12)
