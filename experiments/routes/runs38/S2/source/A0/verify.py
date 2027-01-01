"""对可达冷却图检查转移，独立穷举末段两个未知变量验证积分次序。"""
import itertools
import time
from check import next_c
import policy as p


def moves(c):
    return [(a,next_c(c,a)) for a in range(5) if not a or not c[a-1]]


def graph():
    states = {(0,0,0,0)}
    while True:
        found = {d for c in states for a,d in moves(c)} - states
        if not found:
            break
        states |= found
    assert len(states)==52
    for c in states:
        assert list(p._moves(c)) == moves(c)


def exact():
    # 合成单一测试状态，不从逐局文件读取。
    c = (0,0,1,4)
    f = (0,4,5,3,2)
    g = (0,4,5,2,3)
    need = 16
    draws = [((0,)+x, 128 if len(set(x)) == 1 else 3)
             for x in itertools.product(range(1,6),repeat=4)]
    totals = [0,0]
    for x, wx in draws:
        choices = []
        for a,u in moves(c):
            paths = [(f[a]+g[b]+x[k],j) for b,v in moves(u)
                     for k,w in moves(v) for j,_ in moves(w)]
            wins = total = 0
            for y, wy in draws:
                score = max(base+y[j] for base,j in paths)
                wins += (score >= need)*wy
                total += score*wy
            choices.append((wins,total))
        for i,v in enumerate(max(choices)):
            totals[i] += wx*v
    assert tuple(totals) == p._five(c,(f,g),5,need,True,{}, {})


graph()
exact()
print('OK CPU',time.process_time())
