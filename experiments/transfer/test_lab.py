"""Exercise the study workflow on a toy task and test exported policies on synthetic frames."""
import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents/skills/learn-observable-task/scripts"))
import lab
import run
from metrics import paired

JUDGE = """
class Game:
    status = 'playing'
    def __init__(self, seed):
        self.case_id = str(seed)
    def image(self):
        return bytes((0, 0, 7))
    def step(self, action):
        if action not in (0, 7):
            raise ValueError()
        self.score = action
        self.status = 'won' if action == 7 else 'lost'

def make(seed, variant):
    return Game(seed)
"""


class GeneratorTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = f = Path(temp.name)
        (f / "judge.py").write_text(JUDGE)
        run.dump(f / "task.json", {"id": "toy", "title": "Toy", "legend": "blue",
                                    "width": 1, "height": 1, "limit": 1})
        self.study = f / "study"
        self.policy = f / "draft.py"
        self.policy.write_text("def decide(rgb): return 0, 'base'")
        lab.prepare(SimpleNamespace(task=f, study=self.study, base=self.policy, v0=self.policy,
                                    rounds=2, **dict.fromkeys(lab.DEFAULTS, 2)))

    def test_resume_select_export_verify(self):
        with contextlib.redirect_stdout(io.StringIO()):
            study = lab.Study(self.study)
            study.train()
            saved = run.load(self.study / "cases/train.json")
            study.propose("no improvement")
            resumed = lab.Study(self.study)
            self.assertEqual("v0", resumed.compare(*resumed.progress(), self.policy))
            resumed.propose("use blue channel")
            self.policy.write_text("def decide(rgb): return rgb[2], 'blue'")
            self.assertEqual("v2", resumed.compare(*resumed.progress(), self.policy))
            self.assertEqual(saved, run.load(self.study / "cases/train.json"))
            out = self.folder / "play-toy"
            lab.Study(self.study).finish(out)
            self.assertEqual("v2", run.check_package(out)["version"])
            self.assertEqual(run.sha(self.policy), run.sha(out / "scripts/policy.py"))
            lab.Study(self.study, verify=True, rerun=True).finish()
            with self.assertRaises(ValueError):
                lab.Study(self.study).propose("after freeze")
            lab.Study(self.study).view("test", ["v0", "v2"], [0], self.folder / "replay")
            self.assertTrue((self.folder / "replay/replay.html").is_file())
            (out / "scripts/policy.py").write_text("# changed")
            with self.assertRaises(ValueError):
                run.check_package(out)

    def test_worker_errors(self):
        task = run.load_task(self.folder)
        old_timeout = run.TIMEOUT
        self.addCleanup(setattr, run, "TIMEOUT", old_timeout)
        run.TIMEOUT = 0.5
        for code, status in [("return 1, 'bad'", "illegal"), ("while True: pass", "timeout"),
                             ("return open('judge.py'), ''", "error"),
                             ("__import__('os').fork()", "error"),
                             ("return __import__('socket').socket(), ''", "error")]:
            self.policy.write_text("def decide(rgb):\n    " + code)
            row, _ = run.episode(task, self.policy, 1)
            self.assertEqual((status, 0), (row["status"], row["score"]))

    def test_reject_tampering_and_duplicates(self):
        study = lab.Study(self.study)
        with self.assertRaises(ValueError):
            study.register("train", {"pairs": [[1, "same"], [2, "same"]]})
        (self.study / "versions/v0.py").write_text("# edited")
        with self.assertRaises(ValueError):
            lab.Study(self.study)
        with self.assertRaises(ValueError):
            paired([{"case": 1}], [{"case": 2}])


class ObservationTest(unittest.TestCase):
    def decisions(self, name, images):
        policy = ROOT / ".agents/skills" / ("play-" + name) / "scripts/policy.py"
        worker = run.Worker(policy, len(images[0]))
        try:
            self.assertIn(worker.receive(), (b"audit", b"seccomp"))
            return [worker.decide(image) for image in images]
        finally:
            worker.close()

    def test_observational_equivalence(self):
        task = run.load_task(ROOT / "experiments/transfer/racks/task")
        # Two possible orders with the same first two deliveries but different third ones.
        first = task.Game([2, 6, 4] + [4, 4, 4]*4)
        second = task.Game([2, 6, 6, 2, 4, 4] + [4, 4, 4]*3)
        self.assertNotEqual(first.case_id, second.case_id)
        histories = []
        for game in (first, second):
            frames = [game.image()]
            game.step(0)
            frames.append(game.image())
            histories.append(frames)
        self.assertEqual(*histories)
        self.assertEqual(*(self.decisions("racks", frames) for frames in histories))

    def test_pixels_matter(self):
        task = run.load_task(ROOT / "experiments/transfer/beacons/task")
        for goal, expected in [(43, "L"), (45, "R")]:
            image = task.Game(44, set(), {goal}).image()
            self.assertEqual(self.decisions("beacons", [image])[0][0], expected)
        with self.assertRaises(ValueError):
            self.decisions("beacons", [bytes(len(image))])


if __name__ == "__main__":
    unittest.main()
