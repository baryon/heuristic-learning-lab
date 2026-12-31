"""Post hoc comparison of development probes within per-tool cap explanations."""
from functools import cache
from itertools import product
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from stages import R,ROLES,OLD,load,read,feedback

CAPS = tuple(map("".join,product("012345",repeat=5)))


@cache
def compatible(rows):
    if not rows:
        return CAPS
    t,y = rows[-1]
    return tuple(k for k in compatible(rows[:-1]) if read(t,k)==y)


def evidence(r):
    d = load(R/r/"failure.json")
    return tuple(map(tuple,d["rows"]))+((d["miss"]["tape"],d["miss"]["slots"]),)


def audit(r):
    rows = evidence(r)
    replies = tuple((v["tape"],v["slots"]) for v in feedback(r))
    live = compatible(rows)
    pairs = {(read(replies[0][0],k),read(replies[1][0],k)) for k in live}
    return dict(prior=[k for k in OLD if k in compatible(rows[:-1])],
                rejected=not any(k in live for k in OLD),
                choices=["".join(sorted(set(x))) for x in zip(*live)],
                before=len(live),patterns=len(pairs),after_first=len(compatible(rows+replies[:1])),
                after_both=len(compatible(rows+replies)))


if __name__=="__main__":
    for author in ROLES:
        print(author,audit(author))
