"""Pure geometry shared by the offline generator and the Supervisor."""
from bisect import bisect_left, bisect_right
from math import sin, cos, hypot, isfinite, fsum, ceil
import json

EPS = 1e-8
A, B = .1035, .098


def require(ok, why):
    if not ok:
        raise ValueError(why)


def parse(text):
    def unique(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "duplicate")
        return result
    return json.loads(text, object_pairs_hook=unique)


def number(v, lo, hi):
    require(type(v) in (float, int) and lo <= v <= hi and isfinite(v), "number")
    return v


def rows(s, key, n):
    require(type(s[key]) is list, key)
    for r in s[key]:
        require(type(r) is list and len(r) == n, key)
        yield r


def station(segments, u, d=0):
    x = min(u, 0)
    y = a = 0.
    for length, turn in segments:
        if u <= 0:
            break
        v = min(u, length)
        half = (turn / length) * v / 2
        chord = v * sin(half) / half if abs(half) > 1e-10 else v
        x += cos(a + half) * chord
        y += sin(a + half) * chord
        a += 2 * half
        u -= v
    u = max(u, 0)
    return x + u*cos(a) - d*sin(a), y + u*sin(a) + d*cos(a), a


def validate(s, corridor=True):
    require(type(s) is dict and set(s) == set(
        "segments width offset yaw posts paint road verge edge sun".split()), "schema")
    h = number(s["width"], .84, 1.2) / 2
    number(s["yaw"], -.08, .08)
    number(s["offset"], -.08, .08)
    number(s["sun"], 1.25, 1.75)
    for key, lo, hi in (("road",.09,.22), ("verge",.24,.48), ("edge",.78,1)):
        require(type(s[key]) is list and len(s[key]) == 3, key)
        for v in s[key]:
            number(v, lo, hi)
    seg = s["segments"]
    a = 0.
    for length, turn in rows(s, "segments", 2):
        k = number(length, .4, 6) / 1.8
        a += number(turn, -k, k)
        require(abs(a) <= .85 + 1e-12, "heading")
    total = number(fsum(row[0] for row in seg), 6, 11)
    disks = []
    for u, d, r in rows(s, "posts", 3):
        number(u, 1, total-.8)
        m = h-.01-number(r, .045, .095)
        number(d, -m-1e-12, m+1e-12)
        x, y, _ = station(seg, u, d)
        for b, c, q in disks:
            require(hypot(x-b,y-c) > q+r, "posts intersect")
        disks.append((x,y,r))
        # All admitted families leave this strip open. End-to-end validity
        # still requires an actual RGB-only completion at the same budget.
        if corridor:
            require(abs(d)-r >= .144, "corridor")
    stripes = []
    for u, v, d, w in rows(s, "paint", 4):
        number(u, 0, total)
        number(v, 0, total)
        require(u < v, "paint length")
        m = h-.08-number(w, .01, .07)/2
        number(d, -m-1e-12, m+1e-12)
        for b,c,e,z in stripes:
            require(v <= b or c <= u or abs(d-e)+1e-12 >= (z+w)/2, "paint overlap")
        stripes.append((u,v,d,w))
    # The initial footprint fits in a disk of radius .143, with <=.08
    # displacement from the origin. No post starts before station 1.
    return total


def samples(seg, lo, hi):
    stations = [lo]
    stop = 0.
    for length, turn in [(0.,0), *seg, (1.,0)]:
        stop += length
        if stop > stations[-1]:
            start, end = stations[-1], min(stop, hi)
            n = max(1, ceil((end-start)/.025))
            stations.extend(start+(end-start)*i/n for i in range(1,n))
            stations.append(end)
        if stop >= hi:
            break
    return stations


def local(p, ref):
    x, y, a = ref
    dx, dy = p[0]-x, p[1]-y
    return dx*cos(a)+dy*sin(a), dy*cos(a)-dx*sin(a)


def cuts(p, q, pose):
    # Segment intersects the slightly inset, oriented body rectangle.
    a,b = local(p,pose), local(q,pose)
    lo,hi = 0.,1.
    for x,y,w in zip(a,b,(A-EPS,B-EPS)):
        if x == y:
            if abs(x)>w:
                return False
        else:
            u,v = (-w-x)/(y-x), (w-x)/(y-x)
            lo,hi = max(lo,min(u,v)), min(hi,max(u,v))
            if lo > hi:
                return False
    return True


class Judge:
    def __init__(self, s):
        seg = s["segments"]
        length = fsum(p[0] for p in seg)
        self.h = s["width"]/2
        self.gates = [station(seg,length*i/4) for i in range(1,5)]
        self.posts = [(*station(seg,u,d)[:2],r) for u,d,r in s["posts"]]
        self.count = 0
        self.last = (0.,s["offset"],s["yaw"])
        self.sides = []
        for d in (-self.h,self.h):
            side = [station(seg,u,d)[:2] for u in samples(seg,-1.,length+1)]
            xs = [p[0] for p in side]
            require(all(a < b for a,b in zip(xs,xs[1:])), "reversed boundary")
            self.sides.append((xs,side))

    def outside(self, pose):
        # Initial containment plus continuous paths with < body length
        # per step preclude loss of containment without a boundary crossing.
        x,y,_ = pose
        for j,(xs,side) in enumerate(self.sides):
            if xs[0] <= x < xs[-1]:
                k = bisect_right(xs,x)
                t = (x-xs[k-1])/(xs[k]-xs[k-1])
                edge = side[k-1][1]*(1-t)+side[k][1]*t
                if (edge-y)*(1-2*j) > EPS:
                    return True
            lo = max(0,bisect_left(xs,x-.15)-1)
            hi = min(len(side)-1,bisect_right(xs,x+.15))
            if any(cuts(side[i],side[i+1],pose) for i in range(lo,hi)):
                return True
        if x < -1 or local(pose,self.gates[-1])[0] > 1:
            return True
        return any(cuts(self.sides[0][1][k],self.sides[1][1][k],pose) for k in (0,-1))

    def tick(self, pose, native, step):
        geom = []
        for i,(x,y,r) in enumerate(self.posts):
            u,v = local((x,y),pose)
            if hypot(max(abs(u)-A,0),max(abs(v)-B,0)) <= r+EPS:
                geom.append(i)
        if geom or native:
            return "contact",geom
        if self.outside(pose):
            return "outside",[]
        passed = False
        for i,gate in enumerate(self.gates):
            u,v = local(pose,gate)
            prev = local(self.last,gate)[0]
            if i >= self.count and prev < 0 <= u and abs(v) <= self.h+EPS:
                if self.count != i or passed:
                    return "order",[]
                if i < 3:
                    self.count += 1
                    passed = True
        self.last = pose
        x,y = local(pose,self.gates[-1])
        delta = pose[2]-self.gates[-1][2]
        if abs(y) <= self.h+EPS and x >= A*abs(cos(delta))+B*abs(sin(delta))-EPS:
            return ("pass" if self.count == 3 else "order"),[]
        return ("timeout" if step >= 3000 else ""),[]
