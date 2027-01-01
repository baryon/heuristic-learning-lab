import json
from pathlib import Path

import baseline
import judge


def inspect_game(game, left, cid):
    frame = game.image()
    assert type(frame) is bytes and len(frame) == 300
    assert game.case_id == cid
    pixels = [frame[j:j+3].hex().upper() for j in range(0, 300, 3)]
    bands, targets = [], []
    for i in range(4):
        for half, color, dest in ((0, "FFB43C", bands), (1, "46D6D0", targets)):
            start = 20 * i + 10 * half
            row = pixels[start:start+10]
            assert set(row) == {color, "202C40"}
            assert row.count(color) == 3
            dest.append([int(p == color) for p in row])
    time = pixels[80:87] + pixels[90:97]
    assert time == ["F0F4FF"] * left + ["505C70"] * (14-left)
    assert pixels[87:90] + pixels[97:] == ["000000"] * 6
    hits = sum(a*b for row, goal in zip(bands, targets) for a, b in zip(row, goal))
    assert type(game.score) is int and game.score == 100 * hits // 12
    assert game.status == ("playing" if left else "won" if hits >= 11 else "lost")
    return bands, targets


def reject(game, action):
    before = game.image(), game.status, game.score, game.case_id
    try:
        game.step(action)
    except ValueError:
        assert before == (game.image(), game.status, game.score, game.case_id)
    else:
        raise AssertionError("应拒绝动作")


def run(variant):
    ids = set()
    scores = []
    linked = chained = wrapped = 0
    for seed in range(100):
        game = judge.make(seed, variant)
        cycle = judge.make(seed, variant)
        cid = game.case_id
        assert type(cid) is str and cid not in ids
        ids.add(cid)
        assert cycle.case_id == cid and game.image() == cycle.image()
        try:
            game.case_id = "x"
        except AttributeError:
            pass
        else:
            raise AssertionError("case_id 可改写")
        for action in (-1, 5, False, 1.0, "3", None):
            reject(game, action)
        rows, goals = inspect_game(game, 14, cid)
        for row, goal in zip(rows, goals):
            allowed = range(10) if variant == "standard" else range(2, 10)
            assert sum(row[-d:] + row[:-d] == goal for d in allowed) == 1
        for scenario in (game, cycle):
            rows, goals = inspect_game(scenario, 14, cid)
            for t in range(14):
                if scenario is game:
                    action, why = baseline.decide(scenario.image())
                    assert type(action) is int and 0 <= action <= 4
                    assert type(why) is str and why
                    assert baseline.decide(scenario.image()) == (action, why)
                else:
                    action = (seed + t) % 5
                expected = rows.copy()
                if action != 4:
                    row = rows[action]
                    expected[action] = row[-1:] + row[:-1]
                    if row[-1]:
                        other = (action + 1) % 4
                        next_row = rows[other]
                        linked += 1
                        chained += next_row[-1]
                        wrapped += int(other == 0)
                        expected[other] = next_row[-1:] + next_row[:-1]
                scenario.step(action)
                rows, fixed = inspect_game(scenario, 13 - t, cid)
                assert rows == expected and fixed == goals
            for action in range(5):
                reject(scenario, action)
        scores.append(game.score)
    assert linked and chained and wrapped
    print(variant, len(ids), "cases, links/blocked cascades/wraps", linked, chained, wrapped)
    print("baseline mean", sum(scores)/len(scores), "wins", sum(x >= 91 for x in scores),
          "perfect", scores.count(100))


if __name__ == "__main__":
    config = json.loads(Path(__file__).with_name("task.json").read_text(encoding="utf-8"))
    assert (config["width"], config["height"], config["limit"]) == (10, 10, 14)
    for variant in ("standard", "stress"):
        run(variant)
