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


def search(state, depth, energy, peak, total):
    best = -1000
    for t in (-1, 1):
        node = state
        e, high, area = energy, peak, total
        for i in range((1, 3, 3, 3, 2)[depth]):
            b = node[1]
            node = step(node, t)
            if depth == 0:
                first = node
            e += t*(node[1]-b)
            c = cos(node[0])
            h = -c - cos(node[0]+node[1])
            if h > 1.015:
                score = 200 - 3*depth - i + .25*h
                break
            quality = h+2 + .8*(1-c)
            high = max(high, quality)
            area += quality
        else:
            if depth == 4:
                score = min(e, 29) - .4*max(0, e-31) + 4*high + .1*area
            else:
                score = search(node, depth+1, e, high, area)
        if score > best:
            best = score
            if depth == 0:
                choice = t, first
    if depth == 0:
        return choice
    return best


def decide(rgb):
    global prediction
    a, b, u, v = state = observe(rgb)
    c = cos(b)
    e = (19.6 - 14.7*cos(a) - 4.9*cos(a+b)
         + (.5*(3.5+c)*u+(1.25+.5*c)*v)*u + .625*v*v)
    t, prediction = search(state, 0, e, 0, 0)
    return 1+t, f"预测摆高与做功，当前能量 {e:.1f}"
