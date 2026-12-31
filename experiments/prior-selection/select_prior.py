"""Replay a finite-menu selector from paired results. See protocol.md."""
import argparse
import csv
import json
from collections import Counter
from math import sqrt
from pathlib import Path
from statistics import mean, stdev

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / 'inductive-bias' / 'cases.csv'
MENU = ('s50', 's90', 's10', 'v1', 'v2', 'p100')
SIZES = (0, 1, 4, 20)
BLOCKS = 25


def load():
    # The selector never receives the source label, seed, attained length, or fallback flags.
    groups = {'standard': [], 'stress': []}
    with DATA.open(newline='') as file:
        for row in csv.DictReader(file):
            group = groups[row['group']]
            group.append(tuple(int(row[policy]) == 60 for policy in MENU))
    if any(len(group) != 40 * BLOCKS for group in groups.values()):
        raise ValueError('Expected 25 consecutive blocks of 40 per condition')
    return groups


def choose(development):
    # max() returns the first of tied maxima. Empty history selects s50.
    return max(range(len(MENU)), key=lambda i: sum(r[i] for r in development))


def compare(training, target, k):
    gains = losses = wins = 0
    diffs = []
    picks = []
    for block in range(BLOCKS):
        i = block * 40
        pick = choose(training[i:i+k])
        picks.append(MENU[pick])
        changes = []
        for row in target[i+20:i+40]:
            wins += row[pick]
            changes.append(int(row[pick]) - int(row[0]))
        gains += changes.count(1)
        losses += changes.count(-1)
        diffs.append(100 * mean(changes))
    avg = mean(diffs)
    # 0.975 quantile, Student t with 24 degrees of freedom.
    margin = 2.063898562 * stdev(diffs) / sqrt(BLOCKS)
    return dict(development_cases=k, choices=dict(Counter(picks)), by_block=picks,
                wins=wins, held_out=20*BLOCKS, gains=gains, losses=losses,
                net_pp=round(avg, 3), ci95_pp=[round(avg-margin, 3), round(avg+margin, 3)])


def run():
    groups = load()
    out = {}
    for test, records in groups.items():
        other = 'stress' if test == 'standard' else 'standard'
        same = [compare(records, records, n) for n in SIZES]
        cross = compare(groups[other], records, 20)
        for line in [*same, cross]:
            if line['wins'] - same[0]['wins'] != line['gains'] - line['losses']:
                raise ValueError('paired results disagree')
        out[test] = {'same': same, 'other_20': cross}
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--print', action='store_true', dest='display')
    args = parser.parse_args()
    result = run()
    if args.display:
        print(json.dumps(result, indent=2))
    elif result != json.loads((HERE / 'results.json').read_text()):
        raise ValueError('Archived selection does not match cases.csv')
    else:
        print('Checked 2 distributions x 25 blocks, including each selected policy.')
