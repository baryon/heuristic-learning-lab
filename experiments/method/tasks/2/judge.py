"""Canyon Wing. All coordinates in task.json are zero based."""
import json
import random


def _rgb(value):
    return bytes.fromhex(value)


BG = _rgb("071020")
SKY = (_rgb("102140"), _rgb("1B3458"))
OFF = _rgb("334460")
WHITE = _rgb("FFFFFF")
MODE = {"standard": _rgb("58FBB4"), "stress": _rgb("FF7548")}
WIND = {-1: _rgb("FF717B"), 0: _rgb("C2CDE1"), 1: _rgb("68A3FF")}
ITEM = {"s": _rgb("39E1FF"), "g": _rgb("FFD447"),
        "b": _rgb("FF68DB"), "p": _rgb("80FD54")}
MARK = {
    "s": (".#.", "###", ".#."),
    "g": (".#.", "###", ".#."),
    "b": ("##.", ".#.", ".##"),
    "p": ("...", "###", "#.#"),
    -1: (".##", "##.", ".##"),
    0: ("...", "###", "..."),
    1: ("##.", ".##", "##."),
}


def _blit(buf, x, y, mark, color):
    for j, line in enumerate(MARK[mark]):
        for i, ch in enumerate(line):
            if ch == "#":
                buf[(y + j) * 32 + x + i] = color


def _terrain(rows):
    buf = [BG] * (32 * 32)
    for r, row in enumerate(rows, 1):
        for c, mark in enumerate(row):
            x, y = c * 3, r * 3 - 1
            bg = SKY[(r+c) % 2]
            for yy in range(y, y+3):
                pos = yy * 32 + x
                buf[pos:pos+3] = [bg] * 3
            if mark != ".":
                _blit(buf, x, y, mark, ITEM[mark])
    return buf


class Flight:
    def __init__(self, variant, rows, winds):
        self.case_id = json.dumps([variant, rows, winds], separators=(",", ":"))
        self.variant, self.rows, self.winds = variant, rows, winds
        self.map = _terrain(rows)
        self.preview = 2 if variant == "standard" else 1
        self.r, self.c, self.v, self.energy = 0, 4, 0, 2
        self.points = self.score = 0
        self.landed = False
        self.status = "playing"

    def image(self):
        buf = self.map.copy()
        buf[0] = MODE[self.variant]
        for i in range(3):
            buf[2+i] = ITEM["b"] if i < self.energy else OFF
            buf[27+i] = WHITE if i == self.v + 1 else OFF
        for i in range(18):
            buf[7+i] = ITEM["s"] if 4*i < self.points else OFF
        buf[31] = ITEM["p"] if self.landed else OFF
        for r, wind in enumerate(self.winds, 1):
            if r <= self.r + self.preview:
                _blit(buf, 29, 3*r-1, wind, WIND[wind])
            else:
                buf[3*r*32+30] = OFF
        offset = (3*self.r or 1)*32 + 3*self.c
        buf[offset:offset+3] = [WHITE] * 3
        return b"".join(buf)

    def step(self, action):
        if self.status != "playing":
            raise ValueError("flight ended")
        if (type(action) is not list or len(action) != 2
                or any(type(x) is not int for x in action)
                or action[0] not in (-1, 0, 1) or action[1] not in (0, 1)):
            raise ValueError("action must be [turn, jet] with integer components")
        turn, jet = action
        if jet:
            if self.energy == 0:
                raise ValueError("jet needs one charge")
            self.energy -= 1
            self.v = turn
            dest = self.c + 2*turn
        else:
            self.v = max(-1, min(1, self.v + turn))
            dest = self.c + self.v + self.winds[self.r]
        self.c = max(0, min(8, dest))
        if dest != self.c:
            self.v = 0
        item = self.rows[self.r][self.c]
        self.r += 1
        if item == "b":
            self.energy = min(3, self.energy + 1)
        elif item in ("s", "g"):
            self.points = min(72, self.points + (8 if item == "s" else 12))
        self.landed = item == "p"
        self.score = self.points + 28 * self.landed
        if self.r == 10:
            self.status = "won" if self.score >= 80 else "lost"


def make(seed, variant):
    if variant not in ("standard", "stress"):
        raise ValueError("unknown variant")
    rng = random.Random(seed)
    rows = []
    for glyphs in ["gssb"] * 9 + ["pp"]:
        row = ["."] * 9
        for c, glyph in zip(rng.sample(range(9), len(glyphs)), glyphs):
            row[c] = glyph
        rows.append("".join(row))
    pool = (-1, 0, 0, 1) if variant == "standard" else (-1, -1, 0, 1, 1)
    return Flight(variant, rows, [rng.choice(pool) for _ in range(10)])
