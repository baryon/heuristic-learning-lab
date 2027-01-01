"""Independent checks on the public game contract and the paired estimator."""
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
from analyze import pool
from organize import TASK,load_task


class Game(unittest.TestCase):
    def setUp(self):
        self.task = load_task(TASK)

    def test_render_and_score(self):
        palette = ["f66569","1ec1a2","ffc64c","9284f8"]
        for variant,preview in (("standard",5),("stress",2)):
            for seed in range(32):
                game = self.task.make(seed,variant)
                rng = Random(f"{variant}/{seed}")
                supply = palette*3
                rng.shuffle(supply)
                order = list(range(12))
                rng.shuffle(order)
                # Independently compute the last visible thread at each crossing.
                def grid(n):
                    rank = [order.index(i) for i in range(12)]
                    return [supply[max(r,c)] if max(r,c)<n else supply[min(r,c)]
                            if min(r,c)<n else "f2e8d1" for r in rank[:6] for c in rank[6:]]
                goal = grid(12)
                self.assertEqual(game.case_id,"/".join("".join("ABCD"[palette.index(x)] for x in xs)
                                                      for xs in (goal,supply)))
                for t in range(13):
                    pic = game.image()
                    self.assertEqual(len(pic),4140)
                    def pixel(x,y):
                        k = 3*(46*y+x)
                        return pic[k:k+3].hex()
                    for start,colors in ((3,goal),(26,grid(t))):
                        self.assertEqual([pixel(start+3*c,4+3*r) for r in range(6) for c in range(6)],colors)
                    self.assertEqual(game.score,sum(a==b for a,b in zip(goal,grid(t))))
                    self.assertEqual(game.status,"playing" if t<12 else "won")
                    for i,color in enumerate(supply):
                        self.assertEqual(pixel(5+3*i,25),"141b30" if i<t else color if i<t+preview else "697e99")
                        self.assertEqual(pixel(5+3*i,28)=="e9c28e",i==t)
                    if t<12:
                        game.step(order[t])
                with self.assertRaises(ValueError):
                    game.step(0)

    def test_reject_action_without_side_effect(self):
        game = self.task.make(0,"standard")
        game.step(0)
        before = game.image(),game.score,game.status
        for x in (0,True,2.0,"2",None,-1,12):
            with self.assertRaises(ValueError):
                game.step(x)
            self.assertEqual((game.image(),game.score,game.status),before)


class Estimator(unittest.TestCase):
    def test_resample_shared_openings(self):
        def rows(bits):
            return [dict(case=i,status="won" if v else "lost",score=v,trace=str(v)) for i,v in enumerate(bits)]
        one,two = rows([1,0,0]),rows([0,1,0])
        r = pool([(one,two),(two,one),(one,one)])
        self.assertEqual((r["gain"],r["loss"],r["lo"],r["hi"]),(2,2,0,0))
        r = pool([(rows([0,0,0]),one)]*3)
        self.assertEqual((r["delta"],r["lo"],r["hi"]),(1/3,0,1))
        with self.assertRaises(ValueError):
            pool([(one,two[::-1])])


if __name__=="__main__":
    unittest.main()
