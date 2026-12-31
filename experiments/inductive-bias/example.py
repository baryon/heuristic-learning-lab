"""Recreate the first differing placement of s90 and s10 for one archived case."""
import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location("experiment", Path(__file__).with_name("run.py"))
study = importlib.util.module_from_spec(spec)
spec.loader.exec_module(study)


def trace(policy):
    game = study.judge.make(2138473444, "standard")
    study.v2.weights = study.PRIORS[policy]
    history = []
    while game.status == "playing":
        rgb = game.image()
        action = study.choose(rgb, True, len(history))
        size, free = study.v2.observe(rgb)
        weights = study.v2.weights
        # Compute the diagnostics from the public frame and posterior only.
        percentages = {}
        for i, capacity in enumerate(free):
            if capacity < size:
                continue
            after = free.copy()
            after[i] -= size
            space = tuple(sorted(after, reverse=True))
            mass = sum(w for items, w in weights.items() if study.v2.possible(items, space))
            percentages[i] = round(100 * mass / sum(weights.values()), 3)
        history.append(dict(size=size, free=free, percentages=percentages, action=action))
        game.step(action)
    return history, game.score


if __name__ == "__main__":
    a, x = trace("s90")
    b, y = trace("s10")
    for i, (p, q) in enumerate(zip(a, b), 1):
        if p["action"] != q["action"]:
            print("First divergence at step", i, "(zero-based rack IDs)")
            print("s90", p, "final score", x)
            print("s10", q, "final score", y)
            break
