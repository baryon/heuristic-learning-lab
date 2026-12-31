"""Apply torque in the direction of the elbow motion to inject mechanical energy."""
import math

TICK = bytes.fromhex("50e4c4")
SCALES = (1, 1, 1, 1, 4 * math.pi, 9 * math.pi)


def observe(rgb):
    values = []
    for row, scale in enumerate(SCALES):
        start = row * 771
        i = rgb.index(TICK, start, start + 771) - start
        values.append((i // 3 - 128) * scale / 128)
    return values


def decide(rgb):
    _, _, _, _, _, speed = observe(rgb)
    return (2 if speed >= 0 else 0), f"顺肘关节角速度 {speed:.2f} 加力"
