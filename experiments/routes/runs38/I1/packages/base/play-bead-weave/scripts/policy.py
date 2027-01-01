"""只比较当前四个列首与串尾的接法。"""


def decide(rgb):
    def pixel(x, y):
        i = 3 * (21 * y + x)
        return rgb[i:i + 3]

    def bead(x, y):
        color = pixel(x, y)
        pattern = tuple(pixel(x + dx, y + dy) == color
                        for dy in (-1, 0, 1) for dx in (-1, 0, 1))
        return color, pattern

    last_color, last_shape = bead(2, 2)
    previous = pixel(17, 2)
    chosen, reason, best = 0, '当前无可接珠。', -1
    for c in range(4):
        color, shape = bead(2 + 5 * c, 7)
        if color == b'\x10\x18\x27':
            continue
        same_color = color == last_color
        same_shape = shape == last_shape
        if same_color == same_shape:
            gain, message = 0, '没有能得分的接法，取最左非空列。'
        else:
            link = b'\x53\xe4\xe4' if same_color else b'\xff\x9f\x48'
            gain = 4 if previous == link else 6
            name = '同色' if same_color else '同纹'
            message = name + '衔接，本步可得' + str(gain) + '原始分。'
        if gain > best:
            chosen, reason, best = c, message, gain
    return chosen, reason
