import json
from pathlib import Path

import baseline
import judge


def check_pixels(game, shown):
    image = game.image()
    assert type(image) is bytes and len(image) == 600
    assert image == game.image()
    dark = "101b30"
    white = "fafafa"
    stripe = white if game.variant == "standard" else "bc83fa"
    pixels = [dark] * 200
    for i in range(4):
        for x in range(game.cool[i]):
            pixels[20 * i + x] = "f25f5c"
        pixels[20 * i + 4] = stripe
        for j, row in enumerate(shown):
            for x in range(row[i]):
                pixels[20 * i + 5 * (j + 1) + x] = ("ffd166", "3ed9d0", "609af8")[j]
    for i in range(game.t):
        pixels[80 + i] = white
    for i in range(game.score):
        pixels[100 + i] = "61d995"
    assert image.hex() == "".join(pixels)
    return image


def reject(game, action):
    before = game.image(), game.status, game.case_id
    try:
        game.step(action)
    except ValueError:
        assert (game.image(), game.status, game.case_id) == before
        return
    raise AssertionError("非法动作未被拒绝")


def replay(game, scripted):
    identity = game.case_id
    events = game.events
    assert type(identity) is str
    try:
        game.case_id = ""
    except AttributeError:
        pass
    else:
        raise AssertionError("case_id 可被改写")
    for bad in (-1, 5, 1.0, False, None, "2", []):
        reject(game, bad)
    ready = [0] * 4
    earned = 0
    for t in range(21):
        assert game.t == t
        assert game.status == ("playing" if t < 20 else "won" if earned >= 76 else "lost")
        assert game.case_id == identity and game.events == events
        assert type(game.score) is int and game.score == earned
        assert game.cool == tuple(max(r - t, 0) for r in ready)
        rgb = check_pixels(game, events[t:t + 3])
        if t == 20:
            break
        if scripted:
            action = (4, 4, 3, 2, 1, 0, 1, 2, 3, 4)[t % 10]
        else:
            action, reason = baseline.decide(rgb)
            assert type(action) is int and 0 <= action <= 4
            assert isinstance(reason, str) and reason
            values = [v if ready[i] <= t else 0 for i, v in enumerate(events[t])]
            assert action == (values.index(max(values)) + 1 if any(values) else 0)
        if action and ready[action - 1] <= t:
            earned += events[t][action - 1]
            ready[action - 1] = t + action + 1
        game.step(action)
    for action in range(5):
        reject(game, action)


def main():
    task = json.loads(Path(__file__).with_name("task.json").read_text(encoding="utf-8"))
    assert (task["width"], task["height"], task["limit"]) == (20, 10, 20)
    for variant in ("standard", "stress"):
        seen = set()
        starts = set()
        for seed in range(100):
            a = judge.make(seed, variant)
            b = judge.make(seed, variant)
            assert a.events == b.events and a.case_id == b.case_id
            assert len(a.events) == 20 and all(len(row) == 4 for row in a.events)
            assert all(type(v) is int and 1 <= v <= 5 for row in a.events for v in row)
            assert a.case_id == variant + "-" + "".join(str(v) for row in a.events for v in row)
            assert a.case_id not in seen
            seen.add(a.case_id)
            starts.add(a.image())
            replay(a, scripted=True)
            replay(b, scripted=False)
        print(variant, "seeds 0..99", "cases", len(seen), "opening images", len(starts), "OK")


if __name__ == "__main__":
    main()
