"""以两分为单位，对每步损失为 0、1、3 的完整动作图做最短路。"""

_COLORS = {0xff6961:0, 0xffd166:4, 0x40d6a0:8, 0x64adff:12}
_PREVIOUS = {0x59:0, 0x53:1, 0xff:2}
_PATTERNS = {0b111111111:0,0b010111010:1,0b101010101:2,0b111010010:3}
_OFFSETS = tuple(3*(21*y+x) for y in (-1,0,1) for x in (-1,0,1))

def _bead(rgb,x,y):
    center = 3*(21*y+x)
    if rgb[center] == 16:
        return None
    pattern = 0
    for d in _OFFSETS:
        pattern = 2*pattern + (rgb[center+d] != 16)
    return _COLORS[int.from_bytes(rgb[center:center+3],'big')] + _PATTERNS[pattern]


def _edge(old,item):
    tail, prev = divmod(old,3)
    if tail == item:
        link = 0
    elif tail >> 2 == item >> 2:
        link = 1
    elif tail & 3 == item & 3:
        link = 2
    else:
        link = 0
    return 3*item+link, (int(prev == link) if link else 3)


_EDGES = tuple(tuple(_edge(old,n) for n in range(16)) for old in range(48))

def _solve(rgb,left):
    columns = []
    for x in (2,7,12,17):
        columns.append([_bead(rgb,x,y) for y in (7,12,17,22)]+[None])
    start = 3*_bead(rgb,2,2)+_PREVIOUS[rgb[177]]
    # 状态包含四个三位列进度、六位串尾及上一接法、当前步数。
    buckets = [[] for _ in range(left*3+1)]
    buckets[0].append((0,start,0,0))
    settled = set()
    for loss,queue in enumerate(buckets):
        while queue:
            pos,old,step,path = queue.pop()
            if step == left:
                return [(path >> (2*i)) & 3 for i in range(left)]
            key = pos | (old << 12) | (step << 18)
            if key in settled:
                continue
            settled.add(key)
            skipped = False
            for j,col in enumerate(columns):
                shift = j*3
                nxt = col[(pos >> shift) & 7]
                if nxt is None:
                    if skipped:
                        continue
                    # 所有空列的效果相同，仅入队一次。
                    after, new, cost = pos, old, 3
                    skipped = True
                else:
                    after = pos + (1 << shift)
                    new,cost = _EDGES[old][nxt]
                buckets[loss+cost].append((after,new,step+1,path | (j << (2*step))))


_moves = []

def decide(rgb):
    global _moves
    left = 16-rgb[1644:1692:3].count(241)
    if left == 16 or left != len(_moves):
        _moves = _solve(rgb,left)[::-1]
    if not _moves:
        return 0,'已走完。'
    action = _moves.pop()
    nxt = _bead(rgb,2+5*action,7)
    if nxt is None:
        return action,'空列耗步，保持当前串尾，终局分数仍最优。'
    state = 3*_bead(rgb,2,2)+_PREVIOUS[rgb[177]]
    new,cost = _EDGES[state][nxt]
    return action, ('更换串尾','同色异纹','异色同纹')[new%3] + '，本步得' + str(6-2*cost) + '分，累计损失最小。'
