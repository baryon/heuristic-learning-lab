"""Audit T24 interventions on individual days before checking aggregates."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import (inputs,archive,streams,verify_old,audit,previous,difference,
                   ROLES,KINDS,ARMS,targeted,truth,DAYS)
from intervene import paths


class Followup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seeds = inputs()
        cls.rows = archive("fresh")

    def test_fresh(self):
        self.assertEqual(len(self.rows),160)
        self.assertEqual(len(self.seeds["prior"]),80)
        self.assertFalse(set(self.seeds["prior"])&set(self.seeds["fresh"]))

    def test_previous(self):
        verify_old(archive("prior"))
        self.assertEqual(self.rows[0],paths(self.seeds["fresh"][0]))

    def test_never_feed_the_future(self):
        for row in self.rows:
            for r in ROLES:
                schedule = row[f"stable-{r}-auto"]["checks"]
                self.assertEqual(len(schedule),10)
                for k in KINDS:
                    a = row[f"{k}-{r}-plan"]["checks"]
                    b = row[f"{k}-{r}-focus"]["checks"]
                    self.assertEqual(list(a),list(b))
                    self.assertEqual({d:v[0] for d,v in a.items()},{d:v[0] for d,v in schedule.items()})

    def test_targeting(self):
        for x in "01234":
            q = targeted(x)
            self.assertEqual(len(q),12)
            self.assertEqual(previous.read(q,x)[-1],"1")
            self.assertEqual(previous.read(q,"")[-1],"0")

    def test_controls(self):
        for i,row in enumerate(self.rows[:12]):
            orders,events = streams(self.seeds["fresh"][i])
            for k in KINDS:
                for r in ROLES:
                    p = {a:row[f"{k}-{r}-{a}"] for a in ARMS}
                    audit(p,events[k],orders)
                    labels = "".join(truth(events[k],d) or "-" for d in range(1,DAYS+1))
                    a,b = p["focus"],p["plan"]
                    x,e = previous.grade(a,orders,events[k],"focus")
                    y,f = previous.grade(b,orders,events[k],"plan")
                    s = difference(a,b,labels,e,f)
                    self.assertEqual(s["first_changed"],0)
                    self.assertEqual(s["cost_delta"],0)
                    self.assertEqual(x["correct"]-y["correct"],s["wins_normal"]+s["wins_changed"]
                                     -s["losses_normal"]-s["losses_changed"])


if __name__=="__main__":
    unittest.main()
