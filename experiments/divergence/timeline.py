"""Draw all selected development triggers. Decode states via the original judge."""
from pathlib import Path
import base64
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from confirm import actions, dossier
from lab import runtime, task, read
from reach import ORDERS, MARKS

COLORS = "红绿蓝黄"


def item(k, digit):
    if k == "M":
        return "".join(COLORS[x] for x in MARKS[digit])
    return "".join(c*n for c, n in zip(COLORS, ORDERS[digit]))


def line(k, p, seq, record=None):
    game = runtime.load_task(task(k)).Game(p.copy())
    rows = []
    for i, move in enumerate(seq):
        if record:
            img, orig, why = record["tape"][i]
            assert img == base64.b64encode(game.image()).decode() and orig == move
        else:
            why = ""
        if k == "M":
            state = f"出口 {COLORS[game.position]} · 已送 {game.score} 件 · 余 {game.remaining} 拍"
            state += "\n前件 " + " / ".join(item(k, q[0]) if q else "空" for q in game.slots)
        else:
            state = "库存 " + " ".join(c+str(n) for c, n in zip(COLORS, game.stock))
            state += " · 上次" + (COLORS[game.last] if game.last >= 0 else "无")
            state += "\n" + ("备货" if i < 2 else f"交第 {i-1} 单 · " + item(k, p[i-2]))
        rows.append([move, state, why])
        game.step(move)
    assert game.status == (record["row"]["status"] if record else "won")
    return rows


def data():
    scenarios = []
    for r in read(HERE/"interventions.json")["records"]:
        name, idx = r["who"], r["id"]
        k = name[0]
        case = dossier(name)["ledger.json"][str(idx)]
        info, a, b = case["body"], case["a"], case["b"]
        event = next(j for j in read(HERE/"reach.json") if j["who"] == name and j["id"] == idx)
        delta = next(i for i, (x, y) in enumerate(zip(info["a"], info["b"])) if x != y)
        field = (f"第 {delta+1} 单" if k == "S" else f"{delta//2} 号匣" + ("后件" if delta%2 else "前件"))
        change = field + "从" + item(k, info["a"][delta]) + "改为" + item(k, info["b"][delta])
        paths = [line(k, info["a"], actions(a), a), line(k, info["b"], actions(b), b),
                 line(k, info["b"], event["b"]["alternative"])]
        scenarios.append(dict(**r, change=change, first=event["first"], loss=event["b"]["loss"], paths=paths))
    return scenarios


def render():
    template = (HERE/"timeline.html").read_text()
    return template.replace("/*DATA*/", json.dumps(data(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"))


if __name__ == "__main__":
    dest = HERE.parents[1]/"docs/divergence.html"
    if "--write" in sys.argv:
        dest.write_text(render())
    assert dest.read_text() == render()
    print("timeline verified", len(data()))
