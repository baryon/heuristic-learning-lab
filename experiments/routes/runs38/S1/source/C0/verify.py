"""直接枚举对照，不利用历史逐局材料。"""
import time
start = time.process_time()
from itertools import product
from random import Random
import policy

outcomes = [(0,) + x for x in product(range(1, 6), repeat=4)]

def weight(v, stress):
    if stress:
        return 128 if v[1] == v[2] == v[3] == v[4] else 3
    return 4

def actions(state):
    for a in range(5):
        if a > 0 and state[a - 1]:
            continue
        new = tuple(i if a == i else max(0, t - 1) for i,t in enumerate(state,1))
        yield a,new

for s, lst in policy.NEXT.items():
    assert tuple(actions(s)) == lst

rng = Random(9911)
for stress in (False, True):
    for _ in range(120):
        row = [rng.randint(0,12)] + [rng.choice([-1,-1]+list(range(13))) for _ in range(4)]
        goal = rng.randint(-1,22) if rng.randrange(2) else None
        total = 0
        for v in outcomes:
            value = max(q + v[i] for i,q in enumerate(row) if q >= 0)
            total += weight(v,stress) * (value + (policy.BONUS if goal is not None and value >= goal else 0))
        assert total == policy.average(row,1,stress,goal)

def direct_value(s1, a_points, second, third, remaining, stress, goal, unit, tail):
    # 4、5 拍可选的相机数很少时，在合法子树上直接按观测出现次序枚举。
    paths = {}
    for b,s2 in actions(s1):
        seqs = []
        paths[b] = seqs
        for c,s3 in actions(s2):
            for d,s4 in actions(s3):
                for e,s5 in (actions(s4) if remaining >= 5 else [(0,s4)]):
                    seqs.append(((a_points+second[b]+third[c])*unit + tail[s5],d,e))
    dmax = max(d for seqs in paths.values() for q,d,e in seqs)
    emax = max(e for seqs in paths.values() for q,d,e in seqs)
    def marginal(m):
        counts = {}
        for v in outcomes:
            k = v[:m+1]
            counts[k] = counts.get(k,0) + weight(v,stress)
        return list(counts.items())
    ds, es = marginal(dmax), marginal(emax)
    answer = 0
    for v, wv in ds:
        best = -1
        for paths_b in paths.values():
            val = 0
            for u, wu in es:
                q = max(p+unit*(v[d]+u[e]) for p,d,e in paths_b)
                if goal is not None and q >= goal:
                    q += policy.BONUS
                val += wu*q
            best = max(best,val)
        answer += wv*best
    return answer

count = 0
for stress in (False,True):
    for rem in (4,5,8):
        state = (1,1,0,2)  # 刚才三拍按 4、2、1 曝光
        current,second,third = rng.choices(outcomes,k=3)
        unit,tail = policy.tails(stress)[max(0,rem-5)]
        deficit = 4*rem
        goal = deficit if rem <= 5 else None
        best = -1
        for a,s1 in actions(state):
            args = (s1,current[a],second,third,rem,stress,goal,unit,tail)
            val = direct_value(*args)
            assert val == policy.evaluate(*args,{})
            if val > best:
                best, chosen = val,a
        assert chosen == policy.choose(state,(current,second,third),rem,stress,deficit)
        count += 1
print('graph states',len(policy.NEXT),'averages',240,'decision comparisons',count,'cpu',time.process_time()-start)
