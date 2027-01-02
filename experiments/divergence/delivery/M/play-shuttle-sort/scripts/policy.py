from collections import deque


PORTS = (bytes((255, 0, 0)), bytes((0, 255, 0)),
         bytes((0, 0, 255)), bytes((255, 255, 0)))
BITS = {color: 1 << i for i, color in enumerate(PORTS)}


def decide(rgb):
    if not isinstance(rgb, (bytes, bytearray)) or len(rgb) != 75:
        return 0, "向左复位"
    frame = bytes(rgb)
    x = next((i for i, color in enumerate(PORTS)
              if frame[60 + 3*i:63 + 3*i] == color), 0)

    def mask(j):
        return BITS.get(frame[j:j+3], 0) | BITS.get(frame[j+15:j+18], 0)

    # 每匣用两个掩码记录前后件可选出口。
    slots = []
    for i in range(5):
        front = mask(3*i)
        if front & (1 << x):
            return 2 + i, f"原地送出 {i} 号匣的前件"
        if front:
            slots.append((front, mask(30 + 3*i)))
    if not slots:
        return 0, "向左复位"

    # 沿固定路线，每件都在最早可用的位置送出。
    # 若后件也可在同一位置送出，无需再次移动。
    def covers(path):
        for front, rear in slots:
            for j, port in enumerate(path):
                if port & front:
                    break
            else:
                return False
            if rear and not any(port & rear for port in path[j:]):
                return False
        return True

    queue = deque([(x, ())])
    while queue:
        pos, path = queue.popleft()
        for y in (pos - 1, pos + 1):
            if 0 <= y <= 3:
                route = path + (1 << y,)
                if covers(route):
                    action = int(route[0] > (1 << x))
                    return action, f"沿最短清空路线向{'右' if action else '左'}移一格"
                if len(route) < 6:
                    queue.append((y, route))
    return int(x < 2), "向中间出口移动"
