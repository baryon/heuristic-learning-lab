"""Check paired windows, contemporaneous feedback and calendar alignment."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import paired,window,prefix
from shift import seeds,cases,records,run_one,GAPS,ARMS,WINDOW,DAYS,ROLES


class Handoff(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seeds = seeds()
        cls.rows = records()

    def test_bounds(self):
        self.assertEqual(len(self.seeds),256)
        self.assertEqual(len(self.rows),256)
        for seed in self.seeds:
            orders,conditions = cases(seed)
            self.assertEqual(len(orders),DAYS)
            for g,v in conditions.items():
                self.assertEqual(v[0],conditions[0][0])
                self.assertEqual(v[1][2],conditions[0][1][2])
                self.assertEqual(v[1][0]-v[0][1],g)
                self.assertLessEqual(v[1][0]+WINDOW,DAYS+1)

    def test_replay(self):
        self.assertEqual(run_one(self.seeds[0]),self.rows[0])

    def test_common_prefix(self):
        for seed,row in zip(self.seeds,self.rows,strict=True):
            orders,conditions = cases(seed)
            for r in ROLES:
                for a in ARMS:
                    base = row[f"{r}-0-{a}"]
                    until = conditions[0][0][1]
                    for g in GAPS:
                        self.assertEqual(prefix(row[f"{r}-{g}-{a}"],until),prefix(base,until))

    def test_matched_days(self):
        for seed,row in zip(self.seeds[:16],self.rows[:16],strict=True):
            orders,conditions = cases(seed)
            for g,events in conditions.items():
                for r in ROLES:
                    paths = {a:row[f"{r}-{g}-{a}"] for a in ARMS}
                    pair,skipped = paired(paths,events)
                    p,f,_ = [window(paths[a],events,orders,a) for a in ARMS]
                    self.assertEqual(f["days"]-p["days"],pair["wins"]-pair["losses"])
                    self.assertEqual(f["days"]+f["held"]+f["normal"]+f["other"],WINDOW)
                    self.assertEqual(f["probes"],p["probes"])
                    self.assertTrue(all(events[1][0]<=d<events[1][0]+WINDOW for d in skipped))

    def test_endpoint(self):
        events = [(3,7,"1"),(7,121,"0")]
        orders = ("012340123401",)*120
        for day in (42,43):
            row = dict(states="-"*(day-1)+"0"*(121-day),checks={},miss=[],error="")
            d = window(row,events,orders,"plan")
            self.assertEqual(d["detected"],int(day==42))
            self.assertEqual(d["days"],int(day==42))


if __name__=="__main__":
    unittest.main()
