"""Check both the hidden changes and the limits of the T21 audit."""
import sys
from pathlib import Path
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import report,census,follow
from replay import traces
from mechanism import ALL,NONE,TOOLS,FOCUS,SETTINGS,PER_TOOL,read,probe,compare,errors
from frontier import best
from world import read as previous


class ExceptionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.stats = report()
        cls.samples,cls.orders = traces()

    def test_original(self):
        for t in self.orders+list(FOCUS):
            self.assertEqual(read(t,NONE),previous(t,0))
            self.assertEqual(read(t,ALL),previous(t,5))
        for k,s in self.stats["original"].items():
            self.assertEqual(k in (NONE,ALL),s["true_for_all"])
            self.assertGreater(len(s["live"]),1)
            self.assertEqual(s["uniform"],512)

    def test_probe(self):
        for x in TOOLS:
            t = probe(x)
            self.assertEqual(t.count(x),7)
            self.assertEqual(len(t),12)
            for c in SETTINGS:
                self.assertEqual(read(t,c)[:11],read(t,NONE)[:11])
                self.assertEqual(read(t,c)[-1],str(int(x in c)))

    def test_census(self):
        counts = census()
        self.assertEqual(sum(n[1] for n in counts.values()),8400)
        for n,k in counts.values():
            self.assertEqual(n,3696)
            self.assertEqual(k,1680)
        for c in SETTINGS:
            for m in SETTINGS:
                missed = len(FOCUS)-sum(compare(FOCUS,c,m))
                self.assertEqual(missed*PER_TOOL,errors(c,m)*4)

    def test_early_stop(self):
        for c in SETTINGS:
            pred,sure,steps = follow(self.samples[c],c,"01234")
            self.assertTrue(sure)
            self.assertEqual(pred,c)
            self.assertTrue(all(len(s["live"])>1 for s in steps[:-1]))
            _,sure,steps = follow(self.samples[c],c,"00000")
            self.assertFalse(sure)
            self.assertEqual(len(steps),5)

    def test_expected_scores(self):
        for name,g in self.stats["results"].items():
            b,policy = name.split("-")
            n = int(b)//12
            m = g["total"]
            size = 5**(n-1) if policy=="random" else 1
            self.assertEqual(m["cases"],7*size)
            self.assertEqual(m["false_sure"],0)
            self.assertEqual(m["correct"]-108*size,m["wins"]-m["losses"])
            self.assertLessEqual(m["confirmed"],best(SETTINGS,n)[0]*size)
            if policy=="rotate":
                self.assertEqual(m["confirmed"],best(SETTINGS,n)[0])
        self.assertEqual(best(SETTINGS,5),(7,23))
        self.assertEqual(self.stats["results"]["60-rotate"]["total"]["cost"],23*12)
        self.assertEqual(self.stats["results"]["60-random"][NONE]["confirmed"],24)


if __name__=="__main__":
    unittest.main()
