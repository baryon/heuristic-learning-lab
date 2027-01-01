from time import process_time
start = process_time()
import base64
import json
from collections import Counter

games = json.load(open("base.json"))["games"]
summary = {}
for game in games:
    key = game["variant"], game["status"]
    tally = summary.setdefault(key, Counter())
    history, actions = [], []
    for raw, action, _ in game["frames"]:
        data = base64.b64decode(raw)
        pairs = []
        for i in range(4):
            band = {x for x in range(10) if data[60*i+3*x] == 255}
            hole = {x for x in range(10) if data[60*i+3*x+30] == 70}
            assert len(band)==len(hole)==3
            pairs.append(len(band & hole))
        history.append(sum(pairs))
        actions.append(action)
    tally["count"] += 1
    tally["score"] += game["score"]
    tally["first increases"] += history[1] > history[0]
    tally["hit count falls by 6th"] += any(b < a for a,b in zip(history[:5],history[1:]))
    tally["full before last"] += max(history)==12
    tally["win line before last"] += max(history)>=11
    tally["loses points by end"] += (max(history)*100//12 > game["score"])
    tally["full held"] += (12 in history and all(x==4 for x in actions[history.index(12):]))
for key, c in sorted(summary.items()):
    print(key,c)
print("cpu", process_time()-start)
