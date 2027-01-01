"""分组积分的解析式用合成状态的直接求和校验。"""
import policy as p
import time
import random


def verify():
    rng = random.Random(5674)
    for m in range(5):
        assert sum(w for x,w in p._usable(m)) == 2500
    for i in range(180):
        den = 2500**rng.randrange(10)
        z = [rng.randrange(-5*den,9*den) for _ in range(5)]
        val = sum(w*max(a+k*den for a,k in zip(z,x)) for x,w in p._draws(True))
        assert val == p._linear(z,den)
    for c in [(0,2,3,0), (1,2,3,4), (0,0,0,0)]:
        # 直接积分两拍，不依赖首拍列压缩和第二拍阶梯积分。
        paths = [(a,b) for a,t in p._moves(c) for b,d in p._moves(t)]
        v = sum(wx*wy*max(x[a]+y[b] for a,b in paths)
                for x,wx in p._draws(True) for y,wy in p._draws(True))
        assert v == p._pair(2,c)
    states = {(0,)*4}
    for _ in range(4):
        states |= {d for c in states for _, d in p._moves(c)}
    assert len(states)==52
    for n in range(16):
        for c in states:
            assert p._pair(n,c) >= p._points(n,c)
            for need in (0,76,5*p._slots(n,c)+1):
                r = p._corrected(n,c,need)
                v = (p._UNIT if need==0 else 0) + 76-need
                assert r == (v*2500**n+p._pair(n,c))*2500**n
    print('OK',time.process_time())


if __name__=='__main__':
    verify()
