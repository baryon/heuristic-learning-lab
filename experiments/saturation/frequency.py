"""Exact post hoc disagreement of cumulative and capped models for iid orders."""
from functools import cache


@cache
def equal(c,n,counts=()):
    """Number of length n continuations with every position equal under both models.

    counts holds the visit counts of the used tools in most-recent-first order.
    Every unused tool is after all used tools in both cabinets. Its old position
    therefore agrees. Its identity cannot change future disagreement counts.
    """
    if not n:
        return 1
    ways = 0
    if len(counts)<5:
        ways = (5-len(counts))*equal(c,n-1,(1,)+counts)
    for i,x in enumerate(counts):
        if x>=c:
            rank = sum(y>x or (y==x and j<i) for j,y in enumerate(counts))
            limited = sum(y>=c for y in counts[:i])
            if rank!=limited:
                continue
        rest = counts[:i]+counts[i+1:]
        ways += equal(c,n-1,(x+1,)+rest)
    return ways


def different(c,n):
    return 5**n-equal(c,n)


if __name__=="__main__":
    p = different(3,8)/5**8
    print("retained", (1-p)**24,"two uniform tests distinguish",1-(1-p)**2)
    for c in (3,4,5):
        d = different(c,12)
        print("cap",c,"different",d,"of",5**12,"rate",d/5**12,
              "miss all 512",(1-d/5**12)**512)
