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


visits = {}


def decide(rgb):
    board, player, lights = read(rgb)
    visits[player] = visits.get(player, 0) + 1

    def cost(move):
        r, c = move[1]
        near = min(abs(r-y) + abs(c-x) for y,x in lights)
        return near + 2*visits.get((r,c), 0)

    key, dest = min(moves(board, player), key=cost)
    return key, f"走向 {dest}，曼哈顿距离加重访代价 {cost((key, dest))}"
