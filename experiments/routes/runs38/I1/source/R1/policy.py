"""正向枚举有效前缀。相同剩余列、串尾、上一接法仅保留最高分。"""
from itertools import product

_PALETTE = {bytes.fromhex(c): 4*i for i,c in enumerate(('FF6961','FFD166','40D6A0','64ADFF'))}
_MARK = {0x59:0, 0x53:1, 0xff:2}
_GLYPH = {7:0, 6:1, 1:2, 3:3}


def _item(rgb, x, y):
    p = (21*y+x)*3
    hue = _PALETTE.get(rgb[p:p+3])
    if hue is None:
        return None
    # 左上、中上、左中的填充情况唯一确定四种纹样。
    pattern = (rgb[p-66]!=16) + 2*(rgb[p-63]!=16) + 4*(rgb[p-3]!=16)
    return hue + _GLYPH[pattern]


def _transition(tail, previous, item):
    same_hue = item//4 == tail//4
    same_pattern = item%4 == tail%4
    link = 0 if same_hue == same_pattern else 1 if same_hue else 2
    gain = (4 if previous == link else 6) if link else 0
    return item*3 + link, gain


_TRANS = tuple(tuple(_transition(t, prev, a) for a in range(16))
               for t in range(16) for prev in range(3))


def _solve(rgb):
    board = []
    for x in (2,7,12,17):
        col = []
        for y in (7,12,17,22):
            bead = _item(rgb,x,y)
            if bead is None:
                break
            col.append(bead)
        board.append(col)
    lengths = tuple(map(len, board))
    start = _item(rgb,2,2)*3 + _MARK[rgb[177]]
    frontiers = [None]*625
    frontiers[0] = {start: 0}
    for counts in product(*(range(n+1) for n in lengths)):
        a,b,c,d = counts
        idx = a+5*b+25*c+125*d
        states = frontiers[idx]
        frontiers[idx] = None
        if counts == lengths:
            # 高位是原始分，低位的每两位存一步列号。
            best = max(states.values())
            return [(best >> (2*i)) & 3 for i in range(sum(lengths))]
        shift = 2*sum(counts)
        for j,stride in enumerate((1,5,25,125)):
            if counts[j] >= lengths[j]:
                continue
            following = frontiers[idx+stride]
            if following is None:
                following = frontiers[idx+stride] = {}
            bead = board[j][counts[j]]
            bits = j << shift
            for state, value in states.items():
                target, gain = _TRANS[state][bead]
                score = value + (gain << 32) + bits
                if score > following.get(target,-1):
                    following[target] = score


_moves = []

def decide(rgb):
    global _moves
    # 局内无外源变化。由步数条核对缓存位置。
    step = rgb[(21*26+2)*3:(21*26+18)*3:3].count(241)
    if step == 0 or len(_moves) != 16-step:
        _moves = _solve(rgb)[::-1]
    if not _moves:
        return 0, '珠盘已空。'
    action = _moves.pop()
    item = _item(rgb,2+5*action,7)
    start = _item(rgb,2,2)*3 + _MARK[rgb[177]]
    target, gain = _TRANS[start][item]
    return action, ('更换串尾','同色异纹','异色同纹')[target%3] + '，最优交织本步得' + str(gain) + '分。'
