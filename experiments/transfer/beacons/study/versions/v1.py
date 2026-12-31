from collections import deque
from functools import cache


def read(rgb):
    board = {}
    for r in range(10):
        for c in range(10):
            index = ((3*r + 1)*30 + 3*c + 1)*3
            board[r, c] = rgb[index:index+3].hex()
    if set(board.values()) - {"50e4c4", "ffc857", "8da2ba", "192b40"}:
        raise ValueError("unexpected palette")
    player, = (p for p in board if board[p] == "50e4c4")
    lights = {p for p in board if board[p] == "ffc857"}
    return board, player, lights


def moves(board, pos):
    r, c = pos
    for key, dest in (("U", (r-1,c)), ("D", (r+1,c)), ("L", (r,c-1)), ("R", (r,c+1))):
        if dest in board and board[dest] != "8da2ba":
            yield key, dest


# Static walls, one process per map. Each table gives distances to one lamp.
distances = {}


def distances_to(board, goal):
    if goal not in distances:
        table = {goal: 0}
        queue = deque([goal])
        while queue:
            pos = queue.popleft()
            for _, dest in moves(board, pos):
                if dest not in table:
                    table[dest] = table[pos] + 1
                    queue.append(dest)
        distances[goal] = table
    return distances[goal]


@cache
def route(pos, remaining):
    if not remaining:
        return 0, None
    return min((distances[goal][pos] + route(goal, remaining - {goal})[0], goal)
               for goal in remaining)


def decide(rgb):
    board, player, lights = read(rgb)
    for goal in lights:
        distances_to(board, goal)
    cost, goal = route(player, frozenset(lights))
    table = distances[goal]
    key, _ = min(moves(board, player), key=lambda move: table[move[1]])
    return key, f"先到 {goal}，距离 {table[player]}，巡完还需 {cost} 步"
