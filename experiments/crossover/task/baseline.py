"""从当前画面读取两馆布局，按离最近巡签点的步数选方向。"""
from collections import deque


_MOVES = ((0, -1), (1, 0), (0, 1), (-1, 0))


def _distances(rgb, offset):
    floor = set()
    steps = {}
    for y in range(5):
        for x in range(5):
            i = (y * 11 + offset + x) * 3
            color = rgb[i:i + 3]
            if color != b"\x74\x7f\x91":
                floor.add((x, y))
            if color == b"\x4f\xe4\xd9":
                robot = (x, y)
            if color == b"\xff\xc1\x38":
                steps[x, y] = 0
    queue = deque(steps)
    while queue:
        x, y = queue.popleft()
        for dx, dy in _MOVES:
            q = x + dx, y + dy
            if q in floor and q not in steps:
                steps[q] = steps[x, y] + 1
                queue.append(q)
    if not steps:
        return [20] * 4
    x, y = robot
    return [steps.get((x + dx, y + dy), steps[robot]) for dx, dy in _MOVES]


def decide(rgb):
    left, right = _distances(rgb, 0), _distances(rgb, 6)
    def key(d):
        a, b = left[d], right[d]
        return min(a, b), a + b
    action = min(range(4), key=key)
    return action, "向最近的巡签点靠拢，距离相同时兼顾两馆。"
