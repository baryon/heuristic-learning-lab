"""Test T7 secrecy, paired prefixes and segment boundaries on synthetic streams."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from score import common_prefix, compare, decode, first_spell, late
from campaign import inputs, limits, visible, world


class Checks(unittest.TestCase):
    def test_branches(self):
        for seed in range(80):
            f,m,l=limits(seed)
            self.assertTrue(13<=f<=32 and 12<=m-f<=24 and 10<=l-m<=20)
            normal=list(inputs(seed,"stable"))
            fault=list(inputs(seed,"persist"))
            back=list(inputs(seed,"recover"))
            again=list(inputs(seed,"relapse"))
            other=list(inputs(seed,"replace"))
            self.assertEqual(normal[:f-1],fault[:f-1])
            self.assertEqual(fault[:m-1],back[:m-1])
            self.assertEqual(back[m-1:],normal[m-1:])
            self.assertEqual(back[:l-1],again[:l-1])
            self.assertEqual(fault[l-1:],again[l-1:])
            self.assertEqual(other[:m-1],fault[:m-1])
            for (x,y,s,state),(u,v,r,_) in zip(other,normal):
                self.assertEqual((x,s),(u,r))
                self.assertEqual((y-world.outlet(x,state))%4,(v-world.outlet(x,"base"))%4)
            self.assertTrue(all(row[3]=="N" for row in other[m-1:]))

    def test_blind_fields(self):
        row=dict(i=0,status="ok",moves="0"*96,probes="1:20113",alarms="",requests="1")
        data=visible([row],dict(items=[3],kinds=["stable"])).decode().splitlines()
        self.assertEqual(data[0],"line,t,x,action,probe,value,alarm")
        self.assertEqual(data[1].split(",")[4:6],["2011","3"])
        for line,(_,y,s,_) in zip(data[2:],list(inputs(3,"stable"))[1:],strict=True):
            self.assertEqual(line.split(",")[5],str(y) if s else "")
        with self.assertRaises(ValueError):
            decode(dict(row,probes="1:20111"),3,"stable")

    def test_diagnostics(self):
        start,middle,last=limits(30)
        alerts=[dict(split=(start,middle,last),alarms=times)
                for times in ([start],[middle-1],[middle],[start-1,start],[])]
        self.assertEqual(first_spell(alerts),dict(hits=2,wait_steps=4*(middle-start)-1))
        old=dict(split=(start,middle,last),moves="0"*96,steps=[1]*96)
        new=dict(split=old["split"],moves="0"*(last-1)+"Q"+"0"*(96-last),steps=[1]*96)
        for t in (last-1,last,last+1):
            new["steps"][t-1]=0
        self.assertEqual(late([old],[new],2),dict(extra_queries=1,extra_unsuccessful=1,
                         net=-2,mean=-2,ci95=[-2,-2]))

    def test_cut_points(self):
        seed=117
        first,middle,last=limits(seed)
        correct="".join(str(y) for x,y,s,w in inputs(seed,"relapse"))
        wrong=list(correct)
        for t in [first,middle,last,last+1]:
            wrong[t-1]=str((int(correct[t-1])+1)%4)
        def run(moves):
            return decode(dict(status="ok",moves=moves,requests="",probes="",alarms=""),
                          seed,"relapse")
        a,b=run("".join(wrong)),run(correct)
        common_prefix(a,b,first)
        with self.assertRaises(ValueError):
            common_prefix(a,b,first+1)
        d,diff=compare([a],[b],"relapse")
        self.assertEqual(d["phases"],[0,1,1,2])
        self.assertEqual((d["after_switch"],d["recovery"],diff),(2,1,[4]))


if __name__=="__main__":
    unittest.main()
