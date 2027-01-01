def decide(rgb):
    def pixel(x, y):
        return rgb[3 * (x + y * 46)]

    color = next(pixel(5 + 3*i, 25) for i in range(12)
                 if pixel(5 + 3*i, 25) != 20)
    gains = [0] * 12
    for r in range(6):
        for c in range(6):
            target = pixel(3 + 3*c, 4 + 3*r)
            old = pixel(26 + 3*c, 4 + 3*r)
            change = int(color == target) - int(old == target)
            gains[r] += change
            gains[6+c] += change
    marks = [pixel(23, 4 + 3*i) for i in range(6)]
    marks += [pixel(26 + 3*i, 1) for i in range(6)]
    action = max((i for i in range(12) if marks[i] == 242), key=lambda i: gains[i])
    return action, '选取当前得分增量最大的空线位'
