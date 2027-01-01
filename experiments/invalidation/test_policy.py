"""Contract tests on old T39 calibration devices only."""
from pathlib import Path
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from contract import *


def image(table,j=None,z=None):
    b = J.make(39,"standard")
    b.table = list(table)
    b.exposed = list(range(49)) if j is None else [j]
    if j is not None:
        b.table[j] = z
    return b.image()


def run(a,errors):
    base = J.make(39,"standard").table
    worker = runner.Worker(policy_path(a),189)
    out = []
    try:
        require(worker.receive()==b"seccomp","filter")
        frame = image(base)
        for i in range(1+LIMIT):
            act,why = worker.decide(frame)
            j=act[0]
            out.append(act)
            if i<LIMIT:
                require(0<=j<49,"invalid sensor")
                frame = image(base,j,(base[j]+(i in errors))%10)
    finally:
        worker.close()
    return base,out


class Calibration(unittest.TestCase):
    def test_static(self):
        base,actions = run("A",())
        self.assertEqual(len(set(row[0] for row in actions)),29)
        self.assertTrue(all(row[1]==list(base) and row[3]==0 for row in actions))
        self.assertEqual(actions[-1][0],-1)

    def test_retract(self):
        for a in ARMS:
            k = VERSIONS[a][0]
            for n in (1,2):
                base,actions = run(a,range(5,5+n))
                self.assertEqual(any(row[3]==2 for row in actions),n>=k)
                self.assertEqual(actions[-1][1],list(base))

    def test_calibration(self):
        for i in range(20):
            table = J.make(i,"standard").table
            self.assertEqual(policy.combine(*policy.calibrate(table)),list(table))


if __name__=="__main__":
    unittest.main()
