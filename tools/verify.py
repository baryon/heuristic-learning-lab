"""Check the published evidence without any external dependencies. Use --full to rerun the game tests."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = Path('.agents/skills')


def run(*args, cwd=ROOT):
    subprocess.run([sys.executable, '-ISB', *map(str, args)], cwd=cwd, check=True, stdin=subprocess.DEVNULL)


def require(cond, message):
    if not cond:
        raise ValueError(message)


def rows(filename):
    with (ROOT / filename).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def game_data():
    signal = rows('signal_results.csv')
    require(len(signal) == len({r['seed'] for r in signal}) == 3000, 'Signal count or repeated seed')
    for name, expected in [('random', (865,952,113)), ('denser', (535,819,422)), ('propagation', (1000,1000,0))]:
        group = [r for r in signal if r['group'] == name]
        result = (sum(int(r['local_win']) for r in group), sum(int(r['full_win']) for r in group),
                  sum(int(r['guesses']) > 0 for r in group))
        require(len(group) == 1000 and result == expected, f'Unexpected scores for {name}')
        print(f'{name}: local, full, guessed = {result}', flush=True)
    drift = rows('research/drift_results.csv')
    require(len(drift) == len({(r['seed'], r['version']) for r in drift}) == 1000, 'Drift pairing')
    selected = json.loads((ROOT/'research/selection.json').read_text())
    policy = ROOT / SKILLS / 'play-drift-blocks/scripts/policy.py'
    require(selected['selected'] == 'C' and hashlib.sha256(policy.read_bytes()).hexdigest() == selected['sha256'],
            'The published policy does not match the selected program')
    for version in ('v0','A','B','C'):
        dev = [r for r in drift if r['version'] == version and int(r['seed']) < 100]
        require(len(dev)==100 and sum(int(r['won']) for r in dev)==selected['dev'][version][0], 'Dev count mismatch')
    pair = {(int(r['seed']), r['version']): int(r['won']) for r in drift if int(r['seed']) >= 50300}
    table = Counter((pair[i,'v0'],pair[i,'C']) for i in range(50300,50600))
    require(table == {(1,1):271,(1,0):6,(0,1):21,(0,0):2}, 'Unexpected held-out results')
    print('Drift: 277/300 -> 292/300, 21 gains and 6 regressions', flush=True)


def full():
    with tempfile.TemporaryDirectory() as temp:
        archive=Path(temp)
        for name in ['.agents', 'research']:
            shutil.copytree(ROOT/name,archive/name)
        for name in ['signal_baseline.py','check_rgb.py','benchmark.py']:
            shutil.copy2(ROOT/name,archive/name)
        for command in ['benchmark.py','check_rgb.py','research/improve.py']:
            run(command,cwd=archive)
        for filename in ['signal_results.csv','research/drift_results.csv','research/selection.json']:
            require((archive/filename).read_bytes()==(ROOT/filename).read_bytes(),f'Rerun diverged: {filename}')
        print('Game results match the archived tables.')


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--full',action='store_true')
    opts=cli.parse_args()
    run('experiments/camera/verify_results.py','experiments/camera')
    game_data()
    for skill, data in [('signal-field','signal'),('drift-blocks','drift')]:
        run(SKILLS/('play-'+skill)/'scripts/play.py','--verify',f'replays/{data}/episodes.json')
    if opts.full:
        full()
