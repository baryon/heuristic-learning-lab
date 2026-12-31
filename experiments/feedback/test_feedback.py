"""Independent adapter and statistics checks for T2."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from experiment import judge
from report import comparison, stats


class Checks(unittest.TestCase):
    def test_observation(self):
        task = judge()
        for seed, variant in [(47, "standard"), (97, "stress")]:
            game = task.make(seed, variant)
            ref = task.gym.make("Acrobot-v1")
            options = None if variant == "standard" else {"low": -.3, "high": .3}
            obs, _ = ref.reset(seed=seed, options=options)
            for i in range(500):
                rgb = game.image()
                self.assertEqual(len(rgb), 4626)
                for j, limit in enumerate(task.SCALES):
                    line = rgb[771*j:771*(j+1)]
                    self.assertEqual(line.count(task.TICK), 1)
                    x = line.index(task.TICK) / 3
                    self.assertAlmostEqual(x, round(x))
                    self.assertLessEqual(abs((x-128)*limit/128 - float(obs[j])), limit/256 + 1e-6)
                action = (i // 7) % 3
                obs, _, term, trunc, _ = ref.step(action)
                game.step(action)
                self.assertEqual(game.status, "won" if term else "lost" if trunc else "playing")
                if term or trunc:
                    self.assertEqual(game.score, 500-i if term else 0)
                    break
            self.assertNotEqual(game.status, "playing")
            ref.close()

    def test_failure_cost(self):
        rows = [{"status": s, "score": 0} for s in ("lost", "illegal", "timeout", "error")]
        self.assertEqual(stats(rows)["cost"], 501)

    def test_sign_and_pairing(self):
        b = [{"score": x} for x in (5, 5, 5)]
        c = [{"score": x} for x in (9, 4, 5)]
        result = comparison(b, c, [(0, 1, 2)] * 10000)
        self.assertEqual(result, {"saved": 1, "bootstrap95": [1, 1], "faster": 1,
                                  "same": 1, "slower": 1})
        with self.assertRaises(ValueError):
            comparison(b, c[:-1], [])


if __name__ == "__main__":
    unittest.main()
