"""Paired binary outcomes and per-policy descriptive statistics."""
from collections import Counter
from math import comb, sqrt
from statistics import median


def ranking(rows):
    return [sum(r["status"] == "won" for r in rows), sum(r["score"] for r in rows)]


def wilson(wins, n):
    z = 1.959963984540054
    p = wins / n
    center = p + z*z / (2*n)
    d = z * sqrt(p*(1-p)/n + z*z/(4*n*n))
    return [round(max(0, min(1, bound / (1 + z*z/n))), 6) for bound in (center-d, center+d)]


def describe(rows):
    n = len(rows)
    wins, score = ranking(rows)
    return {"n": n, "wins": wins, "rate": round(wins/n, 6), "wilson95": wilson(wins, n),
            "mean_steps": round(sum(r["steps"] for r in rows)/n, 3),
            "mean_score": round(score/n, 3), "median_score": median(r["score"] for r in rows),
            "status": dict(Counter(r["status"] for r in rows))}


def paired(old, new):
    if not old or [r["case"] for r in old] != [r["case"] for r in new]:
        raise ValueError("unpaired data")
    pairs = Counter((a["status"] == "won", b["status"] == "won") for a,b in zip(old,new))
    gains, losses = pairs[False,True], pairs[True,False]
    n = gains + losses
    p = min(1, 2 * sum(comb(n, i) for i in range(min(gains, losses)+1)) / 2**n)
    return {"gain": gains, "regression": losses, "both_won": pairs[True,True],
            "both_lost": pairs[False,False], "delta": round((gains-losses)/len(old), 6),
            "exact_two_sided_p": float(f"{p:.6g}")}
