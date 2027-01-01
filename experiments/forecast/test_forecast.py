"""Unit checks for T32. No randomized trials are started here."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze import (IDS,FINAL,casefile,sealed,load,CODES,stats,paired_rows,brier,difference,resampled_chance,
                     prediction,selection,locked)


class Estimation(unittest.TestCase):
    def test_priority_and_ties(self):
        self.assertTrue(stats([(1,1)]+[(0,-100)]*299)["better"])
        self.assertFalse(stats([(-1,-1)]+[(0,100)]*299)["better"])
        self.assertTrue(stats([(-1,-10),(1,11)])["better"])
        tie = stats([(-1,-10),(1,10)])
        self.assertEqual((tie["better"],tie["equal"],tie["gains"],tie["losses"]),(0,1,1,1))

    def test_pairing(self):
        a = dict(case="a",seed=1,status="won",score=80)
        b = dict(case="b",seed=2,status="lost",score=75)
        self.assertEqual(paired_rows([a],[{**a,"status":"timeout","score":0}]),[(-1,-80)])
        with self.assertRaises(ValueError):
            paired_rows([a,b],[b,a])
        with self.assertRaises(ValueError):
            paired_rows([a,b],[a])

    def test_forecast(self):
        locked()
        for bad in (True,"1",-1,2,float("nan")):
            with self.assertRaises(ValueError):
                prediction(dict(p=bad,reason="ok",risk="test"))
        self.assertEqual(brier(.5,[1,0]),.25)
        self.assertEqual(resampled_chance([(0,0)],reps=8),0)
        self.assertEqual(resampled_chance([(0,1)],reps=8),1)
        self.assertAlmostEqual(resampled_chance([(1,2),(-1,-2)],batch_size=2),.25,delta=.02)

    def test_shared_batches(self):
        data = {}
        for g in CODES:
            x,y = {"B":(0,1),"C":(1,0),"D":(.5,.5)}[g[1]]
            data[g] = dict(forecasts=dict(first=x,last=y),truth=[0,1]*5)
        self.assertEqual(difference(data,reps=200),dict(delta=0,lo=0,hi=0))

    def test_analysis_frozen_before_all_test_draws(self):
        stamp = sealed("analysis-code")
        self.assertLess(max(sealed("last-"+g) for g in CODES),stamp)
        self.assertLess(stamp,min(load(casefile(i,k))["time"] for i in IDS for k in FINAL))

    def test_account_for_unselected(self):
        # If we do not switch, the reference still plays all openings.
        data = {g:dict(adopt={"rule":g=="1B"},standard=stats([(1,3)]),stress=stats([(-1,-2)]))
                for g in CODES}
        result = selection(data,"rule")
        self.assertEqual(result["standard"]["win"],1/9)
        self.assertEqual(result["stress"]["points"],-2/9)


if __name__=="__main__":
    unittest.main()
