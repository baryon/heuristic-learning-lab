from collections import deque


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


def decide(rgb):
    board, player, lights = read(rgb)
    queue = deque([(player, "", 0)])
    seen = {player}
    while queue:
        pos, first, steps = queue.popleft()
        if pos in lights:
            return first, f"最近的灯在 {pos}，绕开墙后距离 {steps}"
        for key, dest in moves(board, pos):
            if dest not in seen:
                seen.add(dest)
                queue.append((dest, first or key, steps + 1))
    raise ValueError("unreachable")
