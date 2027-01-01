"""在修订目录根执行 python3 -B 2/check.py。"""
import time
begin = time.process_time()
import types
import statistics
import policy as test
with open("0/check.py") as f:
    src = f.read().split("sys.setprofile(profile)")[0]
    src = src[:src.index("        if left != limit:")] + src[src.index("        t = time.perf_counter_ns()"):]
    exec(src)
rng.seed(962783)
parent = types.ModuleType("parent")
with open("0/policy.py") as f:
    exec(f.read().replace("for pos in layer:", "for pos in layer:\n            add_edge(4)"), parent.__dict__)


def count(n):
    global search_edges
    search_edges += n


parent.add_edge = count
propagate = test._previous


def measure(layer, head):
    count(4 * layer.bit_count())
    return propagate(layer, head)


test._previous = measure
def total():
    return decisions + search_edges + oracle_edges


def revised(pair, limit):
    global policy
    policy = test
    count(4*limit)
    return play(*pair,limit)


rows = tuple(frozenset([0,i+2,9]) for i in range(4))
assert revised((rows,rows),14) == 12
assert revised((rows, (shift(rows[0]),rows[1],rows[2],shift(rows[3]))),1) == 12
for _ in range(6):
    if total() > 1230000:
        break
    pair = draw(0)
    assert revised(pair,4) == oracle(*pair,4)
print("short oracle edges",oracle_edges,"steps so far",total())
first.clear()
later.clear()
scores = {2:[], 0:[]}
for min_d in (2,0)*20:
    if total() > 1230000:
        break
    pair = draw(min_d)
    policy = parent
    old = play(*pair, 14)
    first.pop()
    new = revised(pair, 14)
    assert new == old
    scores[min_d].append(new)
for d, values in scores.items():
    print("d_min", d, "games", len(values), "wins", sum(s>=11 for s in values),
          "mean", sum(100*s//12 for s in values) / max(1,len(values)))
if first:
    print("first median/max us", statistics.median(first), max(first), "later max us",max(later))
print("decisions", decisions, "search_edges", search_edges, "oracle_edges",oracle_edges)
print("total", total(), "peak KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print("cpu",time.process_time()-begin)
