"""Replay all regular 8x8, eight-hazard boards using the frozen RGB worker."""
from pathlib import Path
import json, subprocess,sys, csv,os
root=Path(__file__).resolve().parent/'.agents/skills/play-signal-field/scripts'
sys.path.insert(0,str(root))
from engine import Game
from vision import render
def check():
    hits=loss=actions=0
    with subprocess.Popen([sys.executable,'-I','-B','-S',str(root/'worker.py')],cwd=root,
                          env={k:os.environ[k] for k in ('WINDIR','SYSTEMROOT') if k in os.environ},
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as w:
        try:
            for row in csv.DictReader((Path(__file__).parent/'signal_results.csv').open()):
                if row['group']=='denser':continue
                g=Game(int(row['seed']),64)
                while not g.done:
                    w.stdin.write(render(g.observe()))
                    w.stdin.flush()
                    a,_=json.loads(w.stdout.readline())
                    g.step(a)
                    actions+=1
                if int(g.status=='won')!=int(row['full_win']): raise ValueError(row)
                hits+=1
                loss+=int(g.status!='won')
        finally:w.stdin.close()
    print('Matched:',hits,'losses:',loss,'actions:',actions)
if __name__=='__main__':check()
