"""仅从版本目录执行。配对公开规则随机盘，复用首版的绘图及计分函数。"""
from time import process_time, perf_counter_ns
begin = process_time()
import importlib.util
import random
import sys
import policy

def load(version, file):
    spec = importlib.util.spec_from_file_location(file, '../%s/%s.py'%(version,file))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

v0 = load(0,'policy')
check = load(0,'check')
sim_steps = 0

def generate(rng,stress):
    rows = []
    for _ in range(4):
        colors = rng.sample(range(4), 2)*2 if stress else list(range(4))
        rng.shuffle(colors)
        rows.append(tuple(c*4+rng.randrange(4) for c in colors))
    return tuple(zip(*rows)), rng.randrange(16), 0

def play(agent, initial, times):
    global sim_steps
    state, raw = initial, 0
    for step in range(16):
        rgb = check.render(bytes(1890), state, step, raw)
        t = perf_counter_ns()
        sim_steps += 1
        action, reason = agent.decide(rgb)
        times[int(step>0)].append((perf_counter_ns()-t)/1000)
        assert type(action) == int and 0 <= action < 4
        assert type(reason) == str and len(reason.encode()) < 1000
        if not state[0][action]:
            continue
        state, gain = check.advance(state, action)
        raw += gain
    return raw

def test(seed=610924,n=32):
    rng = random.Random(seed)
    times = [[[],[]],[[],[]]]
    for stress in (False,True):
        wins = total = 0
        for _ in range(n):
            board = generate(rng,stress)
            left = play(v0,board,times[0])
            right = play(policy,board,times[1])
            assert left == right
            wins += int(right >= 72)
            total += right * 100//96
        print('压力' if stress else '标准',wins,total)
    for label, pair in zip(('父版','新版'),times):
        print(label,'首步和后续P95微秒',*(sorted(v)[(len(v)*95-1)//100] for v in pair))

def edge_cases():
    cases = [((0,0,0,0),)*4, ((0,5,10,15),)*4, ((0,1,2,3),)*4, ((0,4,8,12),)*4]
    maxima = []
    for board in cases:
        initial = board,0,0
        times = [[],[]]
        assert play(v0,initial,[[],[]]) == play(policy,initial,times)
        maxima += times[0]
    print('极端盘首步最大微秒',max(maxima))

if __name__ == '__main__':
    try:
        test()
        edge_cases()
    finally:
        print('步数',sim_steps,'CPU',process_time()-begin)
