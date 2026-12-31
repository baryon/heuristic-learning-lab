"""Cross-check the parallel counter against direct cabinet simulations."""
import itertools
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from study import TOOLS, PERMS, FULL, MAPS, T9, compatible, plans, measure, readout


def matching(tapes, truth):
    answers = [readout(t,truth) for t in tapes]
    def fits(p,q):
        for tape, slots in zip(tapes,answers,strict=True):
            state = TOOLS
            for x,c in zip(tape,slots,strict=True):
                i = int(c)
                if state[i] != x:
                    return False
                if i < 3:
                    state = x + state[:i] + state[i+1:]
                else:
                    state = "".join(state[k] for k in (p if i == 3 else q))
        return True
    return sum(fits(p,q) for p,q in itertools.product(PERMS,repeat=2))


class Designs(unittest.TestCase):
    def test_transition_masks(self):
        for a in MAPS.values():
            for row in a + list(zip(*a)):
                self.assertEqual(sum(row), FULL)
                self.assertTrue(all(value.bit_count()==2880 for value in row))

    def test_margins(self):
        self.assertEqual(compatible(("012","012"),"F"),14400)
        self.assertEqual(compatible(("3","4"),"F"),14400)
        self.assertEqual(compatible(("33","44"),"F"),24*24)
        self.assertEqual(measure(("33","44"))["first"],2)
        self.assertEqual(measure(("00","11"))["first"],0)

    def test_all_historical_answers(self):
        import csv
        with (T9/"history.csv").open() as f:
            for row in csv.DictReader(f):
                for rule in ("F","L"):
                    self.assertEqual(row["slots"],readout(row["tape"],rule))
                    self.assertEqual(compatible((row["tape"],),rule),14400)

    def test_direct_counts(self):
        for pair in [*plans().values(), ("04014204","32322301"),
                     ("40414330","31204403"), ("333","3404"), ("43","0412"), ("4242","3402")]:
            for rule in ("F","L"):
                self.assertEqual(compatible(pair,rule),matching(pair,rule))


if __name__ == "__main__":
    unittest.main()
