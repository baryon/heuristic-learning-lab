"""Interface checks without evaluating any solver or revealing device IDs to developers."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from bench import *


class Contract(unittest.TestCase):
    def test_population(self):
        p = J.population()
        self.assertTrue(4096<=len(p)<=32768 and len(p)==len(set(p)))
        self.assertTrue(all(len(t)==49 and set(t)<=set(range(10)) for t in p))

    def test_unrevealed(self):
        for mode in MODES:
            b = J.make(39,mode)
            rgb = b.image()
            self.assertEqual(len(rgb),189)
            b.table = tuple(v if j in b.exposed else (v+1)%10 for j,v in enumerate(b.table))
            self.assertEqual(rgb,b.image())
            with self.assertRaises(ValueError):
                b.step([b.exposed[0],[0]*49,[0]*7])
            with self.assertRaises(ValueError):
                b.step([-1,[10]*49,[0]*7])

    def test_roles_and_oracle(self):
        for mode in MODES:
            for seed in range(20):
                start = J.make(seed,mode)
                for role in ("A0","B0","C0","A0C","A0B"):
                    game = Channel(role).make(seed,mode)
                    self.assertEqual(game.image(),start.image())
                    for n in range(8):
                        proposed = next(j for j in range(49) if j not in game.exposed)
                        probe = {"B":-1,"C":-2}.get(role[0],proposed)
                        game.step([probe if n<7 else -3,list(game.table),J.optimal(game.table,game.goals)])
                    self.assertEqual(game.status,"won")
                    self.assertEqual(game.score,100)
                    self.assertEqual(len(set(game.exposed)),9)
                    if "B" in role:
                        self.assertEqual(game.exposed,start.stream)
                        if mode=="stress":
                            self.assertTrue(all(2<=j//7<=4 and 2<=j%7<=4 for j in game.exposed))
                    if "C" in role:
                        self.assertEqual(game.exposed,start.uniform)


if __name__=="__main__":
    unittest.main()
