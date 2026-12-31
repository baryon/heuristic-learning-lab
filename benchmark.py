"""Recalculate development-independent signal-board results. Python 3.10+."""
import sys, csv, hashlib
from pathlib import Path
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
sys.path.insert(0,str(base/'.agents'/'skills'/'play-signal-field'/'scripts'))
from engine import Game
from policy import decide
from signal_baseline import decide as local

def certify(env):
    """Independent sufficient test. Only propagate clue equalities and global count."""
    marked=set()
    while not env.done:
        public=env.observe()
        b=public["grid"]
        unseen={(i,j) for i,row in enumerate(b) for j,v in enumerate(row) if v<0}
        equations=[(unseen,public['total'])]
        for i,row in enumerate(b):
            for j,v in enumerate(row):
                if v>0:
                    near=unseen.intersection((y,x) for y in range(i-1,i+2) for x in range(j-1,j+2))
                    equations.append((near,v))
        safe=set()
        while True:
            n=len(marked)
            for region,number in equations:
                if len(region)==number:marked.update(region)
                if len(region & marked)==number:safe.update(region-marked)
            if len(marked)==n:break
        if not safe:return False
        for y,x in sorted(safe):
            if env.done:break
            if env.observe()['grid'][y][x]<0:env.step({'r':y,'c':x})
    return env.status=='won'

def play(g,policy):
    guess=0
    while not g.done:
        action,why=policy(g.observe())
        if '无确定安全格' in why:guess+=1
        g.step(action)
    return (int(g.status=='won'),guess)

if __name__=='__main__':
    print('Policy SHA256',hashlib.sha256((Path(sys.path[0])/'policy.py').read_bytes()).hexdigest())
    with open('signal_results.csv','w',encoding='utf-8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['group','size','hazards','seed','local_win','full_win','guesses'])
        for name,size,total,first in [('random',8,8,71000),('denser',8,12,81000),('propagation',8,8,91000)]:
            class Board(Game):
                SIZE=size
                TOTAL=total
            count=simple=exact=guessed=lost_wo_guess=0
            seed=first
            while count<1000:
                new=lambda:Board(seed,3*size**2)
                if name=='propagation' and not certify(new()):
                    seed+=1
                    continue
                a,_=play(new(),local)
                b,n=play(new(),decide)
                count+=1
                simple+=a
                exact+=b
                guessed+=int(n>0)
                lost_wo_guess+=int(not b and n==0)
                w.writerow([name,size,total,seed,a,b,n])
                seed+=1
            print(name,'screened',seed-first,'n',count,'base',simple,'full',exact,'needed_guess',guessed,'lost_without_guess',lost_wo_guess,flush=True)
