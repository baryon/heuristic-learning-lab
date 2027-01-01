"""在本目录独立模拟公开规则。只打印汇总值。"""
import time
start = time.process_time()
import sys, random, resource
from functools import lru_cache
import policy

dark = bytes.fromhex("101B30")
def bar(value, width, color):
    return bytes.fromhex(color) * value + dark * (width - value)

def frame(stress, cd, t, score, visible):
    out = []
    for i,c in enumerate(cd):
        out.append(bar(c, 4, "F25F5C"))
        out.append(bytes.fromhex("BC83FA" if stress else "FAFAFA"))
        for row, color in zip(visible, ('FFD166','3ED9D0','609AF8')):
            out.append(bar(row[i+1], 5, color))
    out.append(bar(t, 20, "FAFAFA"))
    out.append(bar(score, 100, "61D995"))
    return b''.join(out)


def moves(cd):
    free = tuple(max(0, c-1) for c in cd)
    yield 0, free
    for i,c in enumerate(cd):
        if c == 0:
            yield i+1, free[:i] + (i+1,) + free[i+1:]


def play(stress, rng, times, first):
    rows = []
    for _ in range(20):
        if stress and rng.randrange(4) == 0:
            vals = [rng.randint(1,5)] * 4
        else:
            vals = [rng.randint(1,5) for _ in range(4)]
        rows.append([0] + vals)
    rows += [[0]*5]*2
    @lru_cache(None)
    def oracle(t, cd):
        if t == 20:
            return 0
        return max(rows[t][a] + oracle(t+1, nxt) for a,nxt in moves(cd))
    result = []
    for method in ("baseline","policy","oracle"):
        if method == "policy":
            policy._tail.cache_clear()
            policy._moves.cache_clear()
        cd = (0,)*4
        score = 0
        for t in range(20):
            choices = dict(moves(cd))
            if method == 'policy':
                rgb = frame(stress, cd, t, score, rows[t:t+3])
                start_step = time.process_time()
                action,why = policy.decide(rgb)
                dt = 1000 * (time.process_time()-start_step)
                times.append(dt)
                if t == 0:
                    first.append(dt)
                assert type(action) is int and action in choices and isinstance(why,str)
            elif method == 'baseline':
                action = max(choices,key=lambda a:rows[t][a])
            else:
                action = max(choices,key=lambda a:rows[t][a]+oracle(t+1,choices[a]))
            score += rows[t][action]
            cd = choices[action]
        result.append(score)
    visited = oracle.cache_info().currsize
    oracle.cache_clear()
    assert max(result[:2]) <= result[2]
    return result, visited


def main():
    steps, states = 0,0
    for stress, count, seed in [(True, int(sys.argv[1]), int(sys.argv[3])),
                                (False, int(sys.argv[2]), int(sys.argv[3])+1)]:
        if count == 0: continue
        rng = random.Random(seed)
        times, first = [], []
        won, total = [0]*3, [0]*3
        gained, lost = 0, 0
        for _ in range(count):
            result,visited = play(stress, rng, times, first)
            steps += 3*20
            states += visited
            for i,score in enumerate(result):
                total[i] += score
                won[i] += (score >= 76)
            gained += result[0] < 76 <= result[1]
            lost += result[1] < 76 <= result[0]
        def metrics(t):
            t.sort()
            return tuple(round(x,4) for x in (sum(t)/len(t),t[int(0.95*len(t))],max(t)))
        print(stress,count, seed,"wins",won,"avg", [x/count for x in total], "gained/lost",gained,lost)
        print("ms mean,p95,max",metrics(times),"first",metrics(first),flush=True)
    print("steps", steps, "oracle_nodes",states, "peak_kib",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"cpu", time.process_time()-start)

if __name__=="__main__":
    main()
