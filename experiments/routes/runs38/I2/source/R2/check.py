"""从分配目录用 python3 -B 2/check.py 执行，仅输出两档汇总。"""
import time
start = time.process_time()
import json, random, functools, resource
import policy
rng = random.Random(238105)
colors = [bytes.fromhex(c) for c in ('FF6961', 'FFD166', '40D6A0', '64ADFF')]
modes = [bytes.fromhex(c) for c in ('596882', '53E4E4', 'FF9F48')]
masks = ('111111111', '010111010', '101010101', '111010010')
bg = bytes.fromhex('101827')
grid = bytes.fromhex('36445B')
bar = [bytes.fromhex(c) for c in ('36445B','68829D','ABC0DB','F1F5FF')]
board = [grid if 5<=y<=25 and (x%5==0 or y%5==0) else bg for y in range(30) for x in range(21)]
steps = 0

def sample(stress):
    tail = rng.randrange(4), rng.randrange(4)
    cols = [[] for i in range(4)]
    for j in range(4):
        row = rng.sample(range(4),2)*2 if stress else list(range(4))
        rng.shuffle(row)
        for col,c in zip(cols,row):
            col.append((c,rng.randrange(4)))
    return tail, cols

def render(cols, tail, prev, t, raw):
    cells = board.copy()
    def draw(x,y,b,mask):
        for j, yes in enumerate(mask):
            if yes=='1':
                cells[(y-1+j//3)*21+x-1+j%3] = b
    draw(2,2,colors[tail[0]], masks[tail[1]])
    draw(17,2,modes[prev],masks[0])
    for k,col in enumerate(cols):
        for j,(c,s) in enumerate(col):
            draw(2+5*k,7+5*j,colors[c],masks[s])
    for i in range(16):
        cells[21*26+2+i] = bar[3 if i<t else 0]
        cells[21*28+2+i] = bar[max(0,min(3,raw//2-3*i))]
    return b''.join(cells)

def replay(agent, tail, columns, timing):
    global steps
    cols = [col.copy() for col in columns]
    prev = raw = 0
    predicted = []
    agent._plan.clear()
    for t in range(16):
        rgb = render(cols,tail,prev,t,raw)
        begin = time.perf_counter_ns()
        steps += 1
        k,msg = agent.decide(rgb)
        timing[int(t>0)].append((time.perf_counter_ns()-begin)/1e6)
        assert type(k) is int and 0<=k<4 and cols[k]
        assert len(json.dumps([k,msg])) < 8192
        c,s = cols[k].pop(0)
        kind = 0
        if c==tail[0] and s!=tail[1]:
            kind = 1
        if c!=tail[0] and s==tail[1]:
            kind = 2
        gain = 4+2*(prev!=kind) if kind else 0
        predicted.append(raw+int(msg.split('最高')[1].split('原始')[0]))
        assert '本步得%d分'%gain in msg
        raw += gain
        prev,tail = kind,(c,s)
    assert all(v==raw for v in predicted)
    return raw

def optimum(tail, columns):
    @functools.lru_cache(None)
    def visit(t, pos, last, prev):
        nonlocal transitions, skips
        if t == 16:
            return 0
        best = 0
        for c, used in enumerate(pos):
            transitions += 1
            if used == 4:
                skips += 1
                score = visit(t + 1, pos, last, prev)
            else:
                new = columns[c][used]
                same = (last[0] == new[0], last[1] == new[1])
                kind = {(True,False):1, (False,True):2}.get(same,0)
                nextpos = list(pos)
                nextpos[c] += 1
                score = visit(t + 1, tuple(nextpos), new, kind)
                if kind:
                    score += 4 if kind == prev else 6
            best = max(best, score)
        return best
    transitions = skips = 0
    value = visit(0, (0,0,0,0), tail, 0)
    visit.cache_clear()
    return value,transitions,skips

try:
    timing = [[],[]]
    edges = waits = 0
    for stress in (True,False):
        raw = []
        for _ in range(16):
            game = sample(stress)
            y = replay(policy,*game,timing)
            x,transitions,skips = optimum(*game)
            edges += transitions
            waits += skips
            assert x==y
            raw.append(y)
        print('压力' if stress else '标准',sum(v>=72 for v in raw),sum(v*100//96 for v in raw))
    print('首步及后续 P95 毫秒', [sorted(ts)[(95*len(ts)-1)//100] for ts in timing])
    print('值函数转移',edges,'空列',waits)
finally:
    print('模拟步',steps,'峰值 KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'CPU 秒',time.process_time()-start)
