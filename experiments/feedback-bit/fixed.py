"""Exploratory, post-hoc check against a fixed s90 policy on the held-out cases."""
import csv
from math import sqrt
from pathlib import Path
from statistics import mean, variance

with Path(__file__).with_name('cases.csv').open(newline='') as f:
    rows = list(csv.DictReader(f))
effects = []
for group in ('standard', 'stress'):
    batch_effects = []
    gains = losses = 0
    subset = [r for r in rows if r['group'] == group]
    for start in range(0, len(subset), 14):
        development = subset[start:start+4]
        saw = any(int(r[p+'_frames']) >= 13 for r in development for p in ('v2','p100'))
        selected = 'v2' if saw else 'p100'
        differences = [int(r[selected])-int(r['s90']) for r in subset[start+4:start+14]]
        gains += differences.count(1)
        losses += differences.count(-1)
        batch_effects.append(100*mean(differences))
    effects.append(batch_effects)
    print(group, 'gain', gains, 'loss', losses, 'pp', mean(batch_effects))
delta = mean(mean(series) for series in effects)
error = sqrt(sum(variance(series)/len(series) for series in effects)) / 2
print('Equal-weight average (pp), approximate interval, no selection correction:',
      [round(x, 3) for x in (delta, delta-1.984216952*error, delta+1.984216952*error)])
