"""T11 chronology, reordering, reset and scoring tests."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from run import walk, plan, load
from score import audit, metrics, paired
from world import F,L,PAIRS,PERMS,START,put,readings


class Stopping(unittest.TestCase):
    def test_physics(self):
        self.assertEqual(len(set(PAIRS)),14400)
        self.assertEqual(put("42013",3,F),"14203")
        self.assertEqual(put("42013",3,L),"41203")
        for order in PERMS:
            for j in range(5):
                for rule, dest in ((F,0),(L,max(0,j-2))):
                    perm = list(order)
                    perm.insert(dest,perm.pop(j))
                    self.assertEqual(put(order,j,rule),"".join(perm))

    def test_reset_and_t9(self):
        for r in "BC":
            q = load(plan(r))["queries"]
            tape = "".join(row["tape"] for row in q)
            for rule,key in ((F,"h"),(L,"r")):
                self.assertEqual("".join(readings(tape,rule)), "".join(row[key] for row in q))
        self.assertEqual("".join(readings("444444444",F)),"400000004")

    def test_bad_decisions(self):
        data = walk(choose=lambda a,b:F)
        result = metrics(audit(data,PAIRS))
        self.assertEqual(result["success"],0)
        self.assertEqual(result["lucky"],1)
        self.assertEqual(result["early"],14400)
        self.assertEqual(result["mean"],17)
        data[0]["decision"] = L
        with self.assertRaises(ValueError):
            audit(data,PAIRS)

    def test_first_unique(self):
        rows = [dict(tape="444",slots="400",decision=F),dict(tape="444",slots="420",decision=L)]
        pair = audit(rows,[F,L])
        self.assertEqual([x["first"] for x in pair],[2,2])
        self.assertEqual([x["wasted"] for x in pair],[1,1])
        self.assertEqual(paired(pair,pair)["same"],2)
        rows[1]["slots"] = "421"
        with self.assertRaises(ValueError):
            audit(rows,[F,L])

    def test_full_population(self):
        fixed = "3314023444031243"
        lines = audit(walk(fixed=fixed),PAIRS,fixed)
        for row in lines:
            self.assertEqual(row["path"][0],14400)
            self.assertEqual(row["path"][1],14400)
            self.assertEqual(row["path"][2],2880)
            if row["success"]:
                self.assertEqual(row["wasted"],0)
        self.assertEqual(lines[PAIRS.index(F)]["pulls"],11)
        self.assertEqual(lines[PAIRS.index(L)]["pulls"],10)


if __name__ == "__main__":
    unittest.main()
