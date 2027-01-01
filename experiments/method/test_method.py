"""Behavioral checks for G1 using only synthetic data or the old T30 task."""
from copy import deepcopy
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
from contextlib import redirect_stdout
import io
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_study as coordinator
from run_study import ROOT,Study,lab,locked,evidence,load,load_task,TASKS


def forecast(b):
    t = dict(min_net=0,max_losses=0,min_score=1)
    return dict(round=b["round"],parent=b["parent"],digest=b["digest"],evidence="example",hypothesis="one",
                rival="two",risk="three",revision="four",cases=[
                    dict(index=i,effect="same",why="unchanged") for i in b["examples"][:2]],
                train=t,confirm=t)


class Contracts(unittest.TestCase):
    def test_three_tasks(self):
        for i,threshold,action in (("1",81,lambda t:4),("2",80,lambda t:[0,0]),
                                   ("3",78,lambda t:[1,t//5,t%5,t%3])):
            task = load_task(TASKS/i)
            ids = set()
            for v in ("standard","stress"):
                for seed in range(20):
                    a,b = task.make(seed,v),task.make(seed,v)
                    self.assertEqual(a.case_id,b.case_id)
                    self.assertNotIn(a.case_id,ids)
                    ids.add(a.case_id)
                    for t in range(task.info["limit"]):
                        self.assertEqual(a.status,"playing")
                        self.assertIs(type(a.image()),bytes)
                        self.assertEqual(len(a.image()),task.info["width"]*task.info["height"]*3)
                        with self.assertRaises(ValueError):
                            a.step(None)
                        self.assertEqual((a.image(),a.score,a.status),(b.image(),b.score,b.status))
                        a.step(action(t))
                        b.step(action(t))
                    self.assertEqual(a.status,"won" if a.score>=threshold else "lost")
                    with self.assertRaises(ValueError):
                        a.step(action(0))


class Evidence(unittest.TestCase):
    def test_mixed_outcomes(self):
        rows = [dict(case=i,status="lost" if i<8 else "won",score=i) for i in range(15)]
        self.assertEqual(evidence.examples(rows),[0,1,2,3,4,5,8,9,10])
        b = dict(round=1,parent="v0",digest="h",examples=evidence.examples(rows),rows=rows,confirmation_size=3)
        f = forecast(b)
        with self.assertRaises(ValueError):
            evidence.validate(f,b)
        f["cases"][1]["index"] = 9
        evidence.validate(f,b)
        for change in (dict(parent="v1"),dict(round=2),dict(cases=f["cases"][1:]*2),
                       dict(train=dict(min_net=0,max_losses=0,min_score=0)),dict(digest="other")):
            with self.assertRaises(ValueError):
                evidence.validate({**f,**change},b)
        new = deepcopy(rows)
        new[0]["status"] = new[1]["status"] = "won"
        new[10]["status"] = "lost"
        new[4]["score"] += 2
        actual = evidence.observed(rows,new)
        self.assertEqual(actual,dict(net=1,gains=2,losses=1,score=2))
        self.assertFalse(evidence.meets(actual,f["train"]))
        self.assertTrue(evidence.meets(actual,dict(min_net=1,max_losses=1,min_score=2)))

    def test_confirm_shared_when_g1_submits_first(self):
        src = ROOT.parent/"blind/record/1/v0.py"
        task = ROOT.parent/"blind/task"
        with TemporaryDirectory() as d, redirect_stdout(io.StringIO()):
            root = Path(d)
            dest = root/"studies"
            with patch.multiple(coordinator,ROOT=root,ARCH=root/"records",STUDIES=dest):
                coordinator.stamp("task-1",[],example=load_task(task).make(0,"standard").case_id)
                for g in ("1G0","1G1"):
                    lab.prepare(SimpleNamespace(task=task,study=dest/g,base=src,v0=src,
                                rounds=1,train=4,confirm=3,validation=2,test=1,stress=1))
                coordinator.share("1","train")
                for g in ("1G1","1G0"):
                    s = Study(dest/g)
                    folder = root/"records"/g/"1"
                    s.train()
                    b = evidence.brief(s,folder,1)
                    f = root/"work"/g/"1"
                    if g.endswith("1"):
                        coordinator.obj(f/"forecast.json",forecast(b))
                    else:
                        coordinator.keep(f/"proposal.md",b"test")
                    coordinator.proposal(root/"work",g,1)
                    coordinator.keep(f/"candidate.py",src.read_bytes())
                    coordinator.keep(f/"change.md",b"test")
                    with patch.dict(coordinator.LOCK,rounds=1):
                        coordinator.candidate(root/"work",g,1)
                    first = Study(dest/"1G0").cases["confirm-1"]
                    second = Study(dest/"1G1").cases["confirm-1"]
                    self.assertEqual(first,second)
                self.assertEqual((dest/"1G0/results/confirm-1.v1.csv").read_bytes(),
                                 (dest/"1G1/results/confirm-1.v1.csv").read_bytes())

    def test_real_interface(self):
        locked()
        old = ROOT.parent/"blind"
        src = old/"record/1/v0.py"
        with TemporaryDirectory() as temp:
            root = Path(temp)
            study = root/"study"
            folder = root/"evidence"
            lab.prepare(SimpleNamespace(task=old/"task",study=study,base=src,v0=src,
                                        rounds=1,train=4,confirm=2,validation=1,test=1,stress=1))
            s = Study(study)
            s.train()
            b = evidence.brief(s,folder,1)
            self.assertEqual(set(b["rows"][0]),{"steps","score","status"})
            self.assertEqual(set(load(folder/"frames.json")[0]),{"index","frames"})
            f = forecast(b)
            evidence.predict(s,folder,1,f)
            with self.assertRaises(ValueError):
                evidence.predict(s,folder,1,{**f,"risk":"changed"})
            s.compare(1,"v0",src)
            result = evidence.review(s,folder,1)
            self.assertNotIn("confirm",result)
            self.assertFalse(result["met"])
            self.assertTrue(all(x["hit"] for x in result["cases"]))
            lab.keep(folder/"review.json",result)
            with self.assertRaises(ValueError):
                evidence.audit(s,folder,1)
            s.finish(root/"play-silk-crossing")
            self.assertFalse(evidence.audit(s,folder,1)["met"])


if __name__=="__main__":
    unittest.main()
