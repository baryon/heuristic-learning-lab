def decide(rgb):
    def pixel(x, y):
        k = 96*y + 3*x
        return rgb[k:k+3]

    white = b'\xff\xff\xff'
    pink = b'\xff\x68\xdb'
    r, c = next((r, c) for r in range(10) for c in range(9)
                if pixel(3*c+1, 3*r or 1) == white)
    b = sum(pixel(x, 0) == pink for x in range(2, 5))
    v = next(x-28 for x in (27, 28, 29) if pixel(x, 0) == white)
    y = 3*(r+1)
    w = {b'\xff\x71\x7b': -1, b'\xc2\xcd\xe1': 0, b'\x68\xa3\xff': 1}[pixel(30, y)]
    value = {b'\xff\xd4\x47': 12, b'\x39\xe1\xff': 8, b'\x80\xfd\x54': 28}
    best = None
    for j in range(1 + int(b > 0)):
        for a in (0, -1, 1):
            u = a if j else min(1, max(-1, v+a))
            d = c + (2*a if j else u+w)
            if not 0 <= d <= 8:
                u = 0
                d = min(8, max(0, d))
            item = pixel(3*d+1, y)
            key = (value.get(item, 0), min(3, b-j+(item == pink)), -j, -abs(u), -abs(d-4))
            if best is None or key > best:
                best, move = key, [a, j]
    return move, '优先下一排得分，同分保留电量'
