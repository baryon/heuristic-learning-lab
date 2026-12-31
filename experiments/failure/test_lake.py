"""Check the adapter and the known-probability diagnostic with independent transitions."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from diagnostic import gap, optimal
from report import diff
from study import task


class Checks(unittest.TestCase):
    def test_real_transitions(self):
        engine = task()
        for stress in (False, True):
            game = engine.make((713 << 63) | 665, (stress, .45))
            grid = game.grid
            v = optimal(grid, .45)
            self.assertEqual(v[13][0], 0)
            self.assertTrue(0 <= v[200][0] <= 1)
            for k in (1, 12, 54, 200):
                for s, terrain in enumerate("".join(grid)):
                    if terrain in "HG":
                        self.assertEqual(v[k][s], int(terrain == "G"))
                        continue
                    scores = []
                    for a in range(4):
                        moves = game.env.unwrapped.P[s][a]
                        expected = sum(p * v[k-1][dest] for p,dest,_,_ in moves)
                        scores.append(expected)
                        self.assertAlmostEqual(gap(f"{s:02d}{a}", v[:k+1], .45), v[k][s]-expected)
                    self.assertAlmostEqual(v[k][s], max(scores))
            game.env.close()

    def test_rgb_and_step(self):
        engine = task()
        seed = (981 << 63) | 507
        first, second = [engine.make(seed, (False, .45)) for _ in range(2)]
        self.assertEqual(first.case_id, second.case_id)
        for action in (-1, 4, True, 1.0):
            with self.assertRaises(ValueError):
                first.step(action)
        for i in range(200):
            image = first.image()
            self.assertEqual(len(image), 192)
            self.assertEqual(image, second.image())
            self.assertEqual(image[::3].index(80), first.pos)
            first.step(i % 4)
            second.step(i % 4)
            self.assertEqual(first.status, second.status)
            if first.status != "playing":
                break
        self.assertIn(first.status, ("won", "hole", "expired"))
        self.assertEqual(first.score, int(first.status == "won"))

    def test_pairing(self):
        x = [{"case": i, "score": score} for i,score in enumerate((0,1,0,1,0))]
        y = [{"case": i, "score": score} for i,score in enumerate((1,0,0,1,1))]
        self.assertEqual(diff(x,y), {"gains": 2, "losses": 1, "net": 1, "both_won": 1, "both_failed": 1})
        with self.assertRaises(ValueError):
            diff(x, y[::-1])


if __name__ == "__main__":
    unittest.main()
