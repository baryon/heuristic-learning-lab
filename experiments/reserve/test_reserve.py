"""Schedule, timing and paired arithmetic checks on synthetic inputs."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report import cluster, compare, crossing
from run import MODES, overlay, t7


def external(mode, desired):
    class Policy:
        def decide(self, x, t, left):
            return t % 4, bool(left and t in desired), (1, 2, 0, 0)
    scope = {"Policy":Policy}
    exec(overlay(mode), scope)
    strategy = scope["Policy"]()
    actual = {}
    for t in range(1, 97):
        move, ask, z = strategy.decide(None, t, 4-len(actual))
        if ask:
            actual[t] = z
        if move != t % 4 or len(actual) > 4:
            raise ValueError("action or budget changed")
    return actual


class Reserve(unittest.TestCase):
    def test_prevent_fourth(self):
        schedule = (1, 2, 3, 4, 68)
        for mode, last in zip(MODES, (4, 68, 64, 64), strict=True):
            self.assertEqual(list(external(mode, schedule)), [1, 2, 3, last])
        self.assertEqual(external("hold", (1, 2, 3, 64)), external("auto", (1, 2, 3, 64)))

    def test_resumption(self):
        for schedule in ((), (64,), (65, 66), (12, 58, 64, 68, 90)):
            for mode in ("neutral", "check"):
                actual = external(mode, schedule)
                self.assertEqual(list(actual), sorted(set(schedule) | {64})[:4])
                z = actual[64]
                answers = [t7.world.outlet(z, s) for s in ("base", "K")]
                self.assertEqual(answers, [0, 0] if mode == "neutral" else [3, 1])

    def test_split_inclusive(self):
        found = set()
        for seed in range(600):
            last = t7.limits(seed)[2]
            if last in (63, 64, 65):
                found.add(last)
                rows = list(t7.inputs(seed, "relapse"))
                self.assertEqual(rows[63][3], "K" if last <= 64 else "base")
                self.assertEqual(list(t7.inputs(seed, "recover"))[63][3], "base")
        self.assertEqual(found, {63, 64, 65})

    def test_paired_scores(self):
        steps = [0]*96
        for t in (63, 64, 65, 96):
            steps[t-1] = 1
        row, diffs = compare([dict(score=0, steps=[0]*96)], [dict(score=4, steps=steps)])
        self.assertEqual((row["phases"], diffs), ([1, 1, 2], [4]))
        self.assertEqual(cluster([1, -2], [-1, 2]), dict(mean=0, ci95=[0, 0]))
        self.assertEqual(crossing(-1, 3), 0.25)
        self.assertIsNone(crossing(-1, -3))


if __name__ == "__main__":
    unittest.main()
