from math import sin, cos, atan2, pi

prediction = None


def acc(a, b, u, v, t):
    c, s = cos(b), sin(b)
    m, n = 3.5 + c, 1.25 + .5*c
    g = 4.9*sin(a+b)
    h = 14.7*sin(a) + g - (u + .5*v)*v*s
    y = (t - .5*u*u*s - g + n*h/m)/(1.25 - n*n/m)
    return -(n*y + h)/m, y


def step(state, t):
    a, b, u, v = state
    p, q = acc(a, b, u, v, t)
    x, y = a+.1*u, b+.1*v
    r, s = acc(x, y, u+.1*p, v+.1*q, t)
    j, k = acc(x+.01*p, y+.01*q, u+.1*r, v+.1*s, t)
    z, w = acc(a+.2*u+.02*r, b+.2*v+.02*s, u+.2*j, v+.2*k, t)
    return (a+.2*u+(p+r+j)/150, b+.2*v+(q+s+k)/150,
            u+(p+2*r+2*j+z)/30, v+(q+2*s+2*k+w)/30)


def observe(rgb):
    x, y, c, s, u, v = [(rgb.index(b'\x50\xe4\xc4', i)-i)//3-128
                         for i in range(0, 4626, 771)]
    a, b = atan2(y, x), atan2(s, c)
    u, v = u*pi/32, v*9*pi/128
    if prediction:
        A, B, U, V = prediction
        u = .2*u + .8*(U+2.5*sin(a-A))
        v = .2*v + .8*(V+2.5*sin(b-B))
    return a, b, u, v


def advance(node, moves):
    state, peak, area, i = node
    for t in moves:
        if peak > 100:
            break
        state = step(state, t)
        i += 1
        c = cos(state[0])
        h = -c - cos(state[0]+state[1])
        if h > 1.01:
            peak = 200 - i + .25*h
            break
        q = h+2+.8*(1-c)
        peak = max(peak, q)
        area += q
    return state, peak, area, i


def score(node):
    (a,b,u,v), peak, area, _ = node
    if peak > 100:
        return peak
    c = cos(b)
    e = (19.6 - 14.7*cos(a) - 4.9*cos(a+b)
         + (.5*(3.5+c)*u+(1.25+.5*c)*v)*u + .625*v*v)
    return min(e,29) - .4*max(0,e-31) + 4*peak + .1*area


plan = (1,)*12


def decide(rgb):
    global prediction, plan
    root = (observe(rgb), 0, 0, 0)
    # Re-evaluate the shifted plan and both possible extensions.
    tail = plan[1:]
    end = advance(root, tail)
    best, plan = max((score(advance(end, (t,))), tail+(t,)) for t in (-1,1))

    # Compare against all four-block schedules, sharing their prefixes.
    layer = [(root, ())]
    for _ in range(4):
        layer = [(advance(n, m), p+m) for n,p in layer
                 for m in ((1,1,1), (-1,-1,-1))]
    for n,p in layer:
        value = score(n)
        if value > best:
            best, plan = value, p

    # Backwards sweep keeps each cached prefix valid even after a flip.
    cache = [root]
    for t in plan[:-1]:
        cache.append(advance(cache[-1], (t,)))
    for i in range(11,-1,-1):
        moves = (-plan[i],) + plan[i+1:]
        value = score(advance(cache[i], moves))
        if value > best:
            best, plan = value, plan[:i]+moves
    t = plan[0]
    prediction = step(root[0], t)
    return t+1, f"逐步修正十二步计划，力矩 {t:+d}"
