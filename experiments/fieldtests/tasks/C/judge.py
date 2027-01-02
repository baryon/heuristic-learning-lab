"""Verifier for the ring crane. No dependency on the planner."""
from collections import deque


def scope(s):
    if type(s) is not dict or set(s) != {
        "stacks", "target", "height", "start", "park", "limit"
    }:
        return "invalid"
    if any(type(s[k]) is not int for k in ("height", "start", "park", "limit")):
        return "invalid"
    a, b = s["stacks"], s["target"]
    h, t = s["height"], s["limit"]
    if type(a) is not list or type(b) is not list:
        return "invalid"
    k = len(a)
    if not (3 <= k <= 6 and len(b) == k and 2 <= h <= 4 and 1 <= t <= 28):
        return "invalid"
    if not (0 <= s["start"] < k and 0 <= s["park"] < k):
        return "invalid"
    if any(type(w) is not str or len(w) > h for w in a + b) or a == b:
        return "invalid"
    n = sum(map(len, a))
    if not (3 <= n <= 8 and n < k*h):
        return "invalid"
    for side in a, b:
        if "".join(sorted("".join(side))) != "ABCDEFGH"[:n]:
            return "invalid"
    if (k == 4 and h == 3 and 4 <= n <= 6 and t <= 24
            and s["start"] == s["park"] == 0):
        return "core"
    return "extra"


def witness(s):
    """Meet in the middle over individual ticks, undoing the target half."""
    if scope(s) == "invalid":
        return None
    k, h, t = len(s["stacks"]), s["height"], s["limit"]
    origin = (tuple(s["stacks"]), s["start"], "")
    end = (tuple(s["target"]), s["park"], "")
    inverse = {"L": "R", "R": "L", "P": "D", "D": "P"}

    def successors(state):
        a, i, box = state
        yield "L", (a, (i - 1) % k, box)
        yield "R", (a, (i + 1) % k, box)
        if box and len(a[i]) < h:
            yield "D", (a[:i] + (a[i] + box,) + a[i+1:], i, "")
        if not box and a[i]:
            yield "P", (a[:i] + (a[i][:-1],) + a[i+1:], i, a[i][-1])

    def visit(root, depth):
        paths = {root: ""}
        queue = deque([root])
        while queue:
            state = queue.popleft()
            path = paths[state]
            if len(path) == depth:
                continue
            for op, child in successors(state):
                if child not in paths:
                    paths[child] = path + op
                    queue.append(child)
        return paths

    forward = visit(origin, t // 2)
    backward = visit(end, t - t // 2)
    common = (state for state in forward if state in backward)
    meet = min(common, key=lambda v: len(forward[v])+len(backward[v]), default=None)
    if meet is None:
        return None
    return list(forward[meet]) + [inverse[op] for op in reversed(backward[meet])]


def run(s, actions):
    if scope(s) == "invalid":
        return {"win": False, "steps": 0, "trace": []}
    stacks = list(s["stacks"])
    pos, grip, steps = s["start"], "", 0
    trace = []

    def record(action, error=None):
        row = {"step": steps, "action": action, "stacks": stacks.copy(),
               "pos": pos, "grip": grip}
        if error is not None:
            row["error"] = error
        trace.append(row)

    def result(ok):
        return {"win": ok and stacks == s["target"] and pos == s["park"]
                       and grip == "", "steps": steps, "trace": trace}

    record(None)
    if type(actions) is not list:
        record(None, "not_array")
        return result(False)
    for op in actions:
        if steps == s["limit"]:
            record(None, "over_limit")
            return result(False)
        steps += 1
        if type(op) is not str or op not in ("L", "R", "P", "D"):
            record(None, "unknown")
            return result(False)
        if op in ("L", "R"):
            pos = (pos + (1 if op == "R" else -1)) % len(stacks)
        elif op == "P":
            if grip or not stacks[pos]:
                record(op, "cannot_pick")
                return result(False)
            grip = stacks[pos][-1]
            stacks[pos] = stacks[pos][:-1]
        else:
            if not grip or len(stacks[pos]) == s["height"]:
                record(op, "cannot_drop")
                return result(False)
            stacks[pos] += grip
            grip = ""
        record(op)
    return result(True)
