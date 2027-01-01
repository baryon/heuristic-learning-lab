"""合成状态检查效用编码、独立与共同分布积分和揭示顺序。"""
import random
import time
import policy as p
import itertools


def verify():
    draws = p._draws(True)
    rng = random.Random(1178)
    for _ in range(200):
        curves = [sorted(rng.randrange(9) for _ in range(5)) for _ in range(rng.randrange(5))]
        wait = rng.randrange(9)
        exact = sum(w*max([wait]+[row[x[i+1]-1] for i,row in enumerate(curves)]) for x,w in draws)
        assert exact == p._avg(wait, curves)
    # 将第五拍设为终拍，和 V0 独立的计数递推互校。
    c = (0,0,1,4)
    for _ in range(24):
        f = rng.choice(draws)[0]
        g = rng.choice(draws)[0]
        need = rng.randint(8,20)
        w,v = p._five(c,(f,g),5,need,True,{},{})
        r = p._pressure(c,(f,g),5,need,{},{})
        assert r == w*p._UNIT + v + (76-need)*2500**2
    # 末段多一拍时比较一个固定状态和目标阈值。
    c = (1,0,3,1)
    f = (0,4,5,3,2)
    g = (0,4,5,2,3)
    need = 18
    target = [0]*625
    for a,u in p._moves(c):
        paths = [(f[a]+g[b],k,j,d) for b,v in p._moves(u)
                 for k,t in p._moves(v) for j,d in p._moves(t)]
        for i, (x, wx) in enumerate(draws[::125]):
            group = [[] for _ in range(5)]
            for pfx,k,j,d in paths:
                group[j].append((pfx+x[k],d))
            curves = [tuple(max((p._risk(1,d,need-y-base) for base,d in paths),default=-1)
                            for y in range(1,6)) for paths in group[1:]]
            score = max(p._risk(1,d,need-base) for base,d in group[0])
            exact = sum(wy*max([score]+[row[y[j+1]-1] for j,row in enumerate(curves)])
                        for y,wy in draws)
            assert exact == p._avg(score, curves)
    print('OK',time.process_time())


if __name__=='__main__':
    verify()
