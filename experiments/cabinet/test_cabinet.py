"""Small independent checks on cabinet dynamics and development records."""
import itertools
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run import Runner, world
from reference import update
from develop import answer
from score import decode, prefix, paired


class Cabinet(unittest.TestCase):
    def test_mechanics(self):
        for state in itertools.permutations(range(5)):
            order = "".join(map(str, state))
            for x in range(5):
                for j, rule in enumerate(("F", "S", "T")):
                    after = world.put(order, str(x), rule)
                    self.assertEqual(sorted(after), list(world.START))
                    self.assertEqual(tuple(map(int, after)), update(state, x, j))
        self.assertEqual(world.tape("40", "F"), "41")
        self.assertEqual(world.tape("40", "S"), "44")
        self.assertEqual(world.tape("40", "T"), "40")

    def test_history(self):
        for r in world.history():
            self.assertEqual(world.tape(r["tape"], "F"), r["slots"])
            self.assertLessEqual(max(r["slots"][:-1]), "2")
            self.assertGreater(r["slots"][-1], "2")

    def test_pairing(self):
        for seed in range(50):
            a, b = world.limits(seed)
            seq = {k:list(world.flow(seed, k)) for k in world.KINDS}
            base = seq["stable"]
            for k, r in seq.items():
                self.assertEqual(len(r), 72)
                self.assertEqual(r[:a-1], base[:a-1])
                self.assertEqual([x[1:3] for x in r], [x[1:3] for x in base])
                if k != "hot":
                    self.assertEqual([x[0] for x in r], [x[0] for x in base])
            self.assertEqual(seq["swap"][:b-1], seq["return"][:b-1])
            self.assertEqual(seq["return"][b-1:], base[b-1:])
            self.assertEqual(seq["return"][a-1][3], "S")
            self.assertEqual(seq["step"][a-1][3], "T")

    def test_plan(self):
        fields = "given derived hypothesis rival design reject".split()
        plan = dict.fromkeys(fields, "ok")
        plan.update(queries=[dict(line=1, tape="40", h="41", r="44")], suspect=[1])
        self.assertIn(b"1,40,44", answer(plan, 2, {"kinds":["swap"]}))
        plan["queries"] *= 2
        with self.assertRaises(ValueError):
            answer(plan, 2, {"kinds":["swap"]})

    def test_intervention(self):
        seq = list(world.flow(42, "stable"))
        x = seq[0][0]
        z = str((int(x)+1)%5)
        tape = "".join(item[0] for item in seq)
        def row(z):
            action = z+"-"*71
            text = (z if z != "-" else x)+tape[1:]
            return dict(guesses=world.tape(text,"F"), actual=action,
                        asks=("1" if z!="-" else "0")+"0"*71, offers=(z if z!="-" else x)*72,
                        mode="auto", alarms="0"*72, status="ok")
        base = decode(row("-"),42,"stable",None)
        probe = decode(row(z),42,"stable",None)
        self.assertEqual((base["score"],probe["score"]),(72,71))
        with self.assertRaises(ValueError):
            prefix(base,probe,1)
        with self.assertRaises(ValueError):
            decode(row(z),42,"stable",[])
        self.assertEqual(paired([0]*8)["ci95"],[0,0])

    def test_first_observable_step(self):
        first,end = world.limits(42)
        def run(t):
            return decode(dict(guesses="0"*72, actual="-"*72, asks="0"*72, offers="1"*72,
                               mode="auto", alarms="0"*(t-1)+"1"+"0"*(72-t), status="ok"),
                          42,"return",None)
        self.assertEqual(run(first)["status"],"early")
        self.assertEqual(run(first+1)["wait"],1)
        self.assertEqual(run(end)["status"],"late")

    def test_worker(self):
        r = Runner("Fixed")
        try:
            for _ in range(2):
                out = r.run([(v, False, "0", "F") for v in "401"], "none")
                self.assertEqual(out["guesses"], world.tape("401", "F"))
                self.assertEqual(out["actual"], "---")
        finally:
            r.close()


if __name__ == "__main__":
    unittest.main()
