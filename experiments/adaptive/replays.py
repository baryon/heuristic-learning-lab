"""Compare the first baseline success/failure examples and both blind flip directions."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from host import ROOT,task,policy,runner,rows,cases,check,receipt

EXAMPLES = [("train",17),("train",29),("train",15),("train",51),("blind",1),("blind",3)]
OUT = ROOT/"replay.html"


def render(path):
    episodes = []
    for group,i in EXAMPLES:
        mode,seed,_ = cases(group)[i]
        views = {}
        for label in ("g0","v0"):
            frames = []
            r,_ = runner.episode(task(),policy(label),seed,mode,frames)
            stored = rows(group,label)[i]
            check(r["trace"]==stored["trace"] and r["score"]==stored["score"],"replay")
            views[label.upper()] = [r,frames]
        episodes.append(views)
    runner.replay(path,task().info,episodes)
    labels = [("训练" if group=="train" else "盲测")+str(i)+" 号" for group,i in EXAMPLES]
    path.write_text(path.read_text().replace("'第 '+(i+1)+' 局'",repr(labels)+"[i]"))


if __name__=="__main__":
    if "--record" in sys.argv:
        check(not OUT.exists(),"existing archive")
        render(OUT)
        receipt("replays",[Path(__file__).resolve(),OUT])
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/OUT.name
        render(copy)
        check(copy.read_bytes()==OUT.read_bytes(),"different episode viewer")
    print("T36 paired replay OK")
