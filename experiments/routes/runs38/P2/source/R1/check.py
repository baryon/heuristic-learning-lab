"""在修订目录根执行 python3 -B 1/check.py，使用首版的独立模拟器。"""
import time
begin = time.process_time()
import types
import statistics
import policy as test
with open("0/check.py") as f:
    exec(f.read().split("sys.setprofile(profile)")[0])
rng.seed(782860)
parent = types.ModuleType("parent")
with open("0/policy.py") as f:
    exec(f.read().replace("for pos in layer:", "for pos in layer:\n            add_edge(4)"), parent.__dict__)


def count(n):
    global search_edges
    search_edges += n


parent.add_edge = count
propagate = test._layers


def measure(triggers, perfect, remaining):
    layers, seen = propagate(triggers, perfect, remaining)
    count(4 * sum(group.bit_count() for group in layers[:-1]))
    if len(layers) <= remaining and not seen & perfect:
        count(4 * layers[-1].bit_count())
    count(4 * (len(layers)-1))  # 逆推即使提前结束也按全动作计算
    return layers, seen


test._layers = measure
def total():
    return decisions + search_edges + oracle_edges


for min_d in (2,0):
    scores = []
    for _ in range(14):
        if total() > 1100000:
            break
        pair = draw(min_d)
        policy = parent
        old = play(*pair, 14)
        first.pop()
        policy = test
        new = play(*pair, 14)
        assert new == old
        scores.append(new)
    print("d_min", min_d, "games", len(scores), "wins", sum(s>=11 for s in scores),
          "mean", sum(100*s//12 for s in scores) / max(1,len(scores)))
print("first median/max us", statistics.median(first), max(first), "later max us",max(later))
policy = test
for _ in range(8):
    pair = draw(0)
    assert play(*pair,5) == oracle(*pair,5)
rows = tuple(frozenset([0,i+2,9]) for i in range(4))
assert play(rows, rows, 14) == 12
assert play(rows, (shift(rows[0]),rows[1],rows[2],shift(rows[3])), 1) == 12
print("decisions", decisions, "search_edges", search_edges, "oracle_edges",oracle_edges)
print("total", total(), "peak KiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
print("cpu",time.process_time()-begin)
