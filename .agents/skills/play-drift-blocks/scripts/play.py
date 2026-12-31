"""Start an entire batch with no model at play time. Python 3.10+."""
import os,sys,hashlib,subprocess,json,argparse,random,time,statistics
from pathlib import Path
from datetime import datetime
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from engine import Game
from vision import render,GAME,FIELD,W,H,CELL
digest=lambda b:hashlib.sha256(b).hexdigest()
def fingerprints():
    return {f:digest((HERE/f).read_bytes()) for f in ['vision.py','worker.py','engine.py','policy.py','play.py']}

class Display:
    def __init__(self,delay):
        import tkinter as tk
        self.tk=tk
        self.win=tk.Tk()
        self.win.title('Signal Field' if FIELD else 'Drift Blocks')
        self.win.configure(bg='#142337')
        self.delay=delay
        self.paused=False; self.stopped=False
        self.pic=tk.Label(self.win,borderwidth=0,bg='#142337')
        self.pic.pack(padx=16,pady=12)
        self.caption=tk.Label(self.win,bg='#142337',fg='white',wraplength=390,height=3)
        self.caption.pack(padx=14)
        def toggle(*_):self.paused=not self.paused
        def stop(*_):self.stopped=True
        tk.Button(self.win,text='暂停 / 继续   Space',command=toggle).pack(side='left',padx=14,pady=12)
        tk.Button(self.win,text='停止   Esc',command=stop).pack(side='right',padx=14,pady=12)
        self.win.bind('<space>',toggle)
        self.win.bind('<Escape>',stop)
        self.win.protocol('WM_DELETE_WINDOW',stop)
    def show(self,rgb,caption):
        ppm=f'P6\n{W*CELL} {H*CELL}\n255\n'.encode()+rgb
        self.img=self.tk.PhotoImage(data=ppm,format='PPM').zoom(6 if FIELD else 4)
        self.pic.configure(image=self.img)
        self.caption.configure(text=caption)
        start=time.monotonic()
        while self.paused or time.monotonic()-start<=self.delay/1000:
            self.win.update()
            if self.stopped: raise KeyboardInterrupt
            time.sleep(.015)
    def close(self):self.win.destroy()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--episodes',type=int,default=1)
    p.add_argument('--seed',type=int,default=None)
    p.add_argument('--limit',type=int,default=64 if FIELD else 80)
    p.add_argument('--out',type=Path,default=Path('runs'))
    p.add_argument('--verify',type=Path)
    p.add_argument('--live',action='store_true')
    p.add_argument('--delay-ms',type=int,default=300)
    a=p.parse_args()
    if not (1<=a.episodes<=1000 and 1<=a.limit<=500 and 20<=a.delay_ms<=10000):
        p.error('episodes 1..1000, limit 1..500, delay-ms 20..10000')
    base=a.seed if a.seed is not None else random.SystemRandom().randrange(2**31)
    display=None
    if a.live:
        try:display=Display(a.delay_ms)
        except Exception as exc:print('No display. Saving offline replay.',exc,file=sys.stderr)
    files=fingerprints()
    clean={k:os.environ[k] for k in ('SYSTEMROOT','WINDIR','LANG','LC_ALL') if k in os.environ}
    proc=subprocess.Popen([sys.executable,'-I','-B','-S',str(HERE/'worker.py')],cwd=HERE,env=clean,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    latencies=[]
    def act(raw):
        t=time.perf_counter()
        proc.stdin.write(raw)
        proc.stdin.flush()
        line=proc.stdout.readline()
        if not line: raise RuntimeError('worker exited')
        latencies.append((time.perf_counter()-t)*1000)
        return json.loads(line)
    try:
        if a.verify:
            data=json.loads(a.verify.read_text(encoding='utf-8'))
            if data['game']!=GAME or data['files']!=files:raise ValueError('skill version mismatch')
            for ep in data['episodes']:
                for frame in ep['frames'][:-1]:
                    raw=render(frame['obs'])
                    if digest(raw)!=frame['rgb_sha256'] or act(raw)[0]!=frame['action']:
                        raise ValueError('observation or action differs')
            print(json.dumps(dict(verified_actions=len(latencies),episodes=len(data['episodes']))))
            return
        out=a.out/(GAME+'-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        out.mkdir(parents=True,exist_ok=False)
        data=dict(game=GAME,files=files,episodes=[],limit=a.limit)
        for run in range(a.episodes):
            seed=base+run
            g=Game(seed,a.limit);frames=[]
            while not g.done:
                obs=g.observe()
                raw=render(obs)
                ac,why=act(raw)
                frame=dict(obs=obs,action=ac,reason=why,status=g.status,score=g.score,rgb_sha256=digest(raw))
                frames.append(frame)
                if display:display.show(raw,f'{run+1}/{a.episodes}  ·  {len(frames)}  ·  {why}')
                g.step(ac)
            obs=g.observe()
            reason={'won':'目标已完成。','lost':'探测到隐患。' if FIELD else '没有可用的入场位置。','limit':'已达到步数上限。'}[g.status]
            frames.append(dict(obs=obs,action=None,reason=reason,status=g.status,score=g.score))
            if display:display.show(render(obs),reason+'  '+str(g.score))
            ep=dict(seed=seed,status=g.status,score=g.score,frames=frames)
            data['episodes'].append(ep)
            if g.status!='won':
                with (out/'failures.jsonl').open('a',encoding='utf-8') as f:
                    f.write(json.dumps(dict(seed=seed,status=g.status,score=g.score,steps=len(frames)-1,
                                           final_action=frames[-2] if len(frames)>1 else None),ensure_ascii=False)+'\n')
        if fingerprints()!=files:raise RuntimeError('files changed while running')
        summary=dict(game=GAME,episodes=a.episodes,won=sum(e['status']=='won' for e in data['episodes']),
                     actions=len(latencies),policy=files['policy.py'],first_seed=base,
                     avg_score=round(statistics.mean(e['score'] for e in data['episodes']),3),
                     median_action_ms=round(statistics.median(latencies),4) if latencies else None)
        encoded=json.dumps(data,ensure_ascii=False,separators=(',',':'))
        (out/'episodes.json').write_text(encoded,encoding='utf-8')
        (out/'summary.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
        viewer=(HERE/'viewer.html').read_text(encoding='utf-8')
        (out/'replay.html').write_text(viewer.replace('__DATA__',encoded.replace('<',r'\u003c')),encoding='utf-8')
        print(json.dumps({**summary,'output':str(out.absolute())},ensure_ascii=False,indent=2))
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)
        if display:display.close()
if __name__=='__main__':
    try:main()
    except KeyboardInterrupt:print('Stopped.',file=sys.stderr);sys.exit(130)
