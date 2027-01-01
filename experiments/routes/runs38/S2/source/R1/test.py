"""只做公式测试，不开展额外对局。"""
import time
import random
import policy as p

rng = random.Random(71440)
for stress in (False, True):
    for _ in range(60):
        row = [rng.randrange(-5, 12)]
        for _ in range(4):
            row += sorted(rng.randrange(-5, 15) for _ in range(5))
        brute = sum(w*max(row[0], row[a], row[5+b], row[10+c], row[15+d])
                    for (_,a,b,c,d),w in p._draws(stress))
        assert p._mix(row,stress)==brute
    for _ in range(24):
        c = rng.choice(((0,0,0,0),(1,0,2,3),(0,1,3,2),(0,0,0,4)))
        f = tuple(rng.choice(p._draws(stress))[0] for _ in range(2))
        g = rng.randrange(0,24)
        w, s = p._five(c, f, 5, g, stress, {}, {})
        assert p._prob(c,f,5,g,stress,{}, {})==w*p._UNIT + s-g*2500**2
print('OK CPU', time.process_time())
