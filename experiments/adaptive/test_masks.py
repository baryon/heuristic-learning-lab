"""Cross-check penultimate/final reachability against direct action enumeration."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import policy,rows


def program(name):
    obj = {}
    exec(compile(policy(name).read_text(),name,"exec"),obj)
    return obj


def orders(peak):
    return [(v,q,2+q+p) for v in [0,1,2,3,4,peak,peak] for q in (1,2,3) for p in range(3)]


def outcomes(w,c,roads,order):
    for i in range(4):
        b = w.copy()
        b[i] = min(7,b[i]+1)
        yield b,c,0
    v,q,g = order
    for j,i in enumerate(roads[v]):
        if w[i]>=q+j:
            b,h = w.copy(),c.copy()
            b[i] -= q+j
            h[v] += 1
            yield b,h,g+7*(h[v]==2)


def direct(w,c,roads,order,last):
    return max(g+k for b,h,g in outcomes(w,c,roads,order)
               for _,_,k in outcomes(b,h,roads,last))


class Masks(unittest.TestCase):
    def test_reachability(self):
        mask = program("v3")["terminal_masks"]
        for r in rows("train","v2")[:5]:
            s = r["visible"][8]
            w,c,roads = s["water"],s["count"],s["routes"]
            peak = s["hot"][2]
            values = [[direct(w,c,roads,o,p) for p in orders(peak)] for o in orders(peak)[:45]]
            for score in (52,53,58,63,66,67,73,78,80,81):
                expected = [sum(1<<k for k,val in enumerate(row) if score+val>=81) for row in values]
                self.assertEqual(mask(w,c,score,roads,peak),expected)

    def test_equal_prefix(self):
        for a,b in zip(rows("train","v2"),rows("train","v3"),strict=True):
            self.assertEqual(a["actions"][:8],b["actions"][:8])


if __name__=="__main__":
    unittest.main()
