"""验证画面、运行接口、计分、分布、示范轨迹与独立族。"""

import base64
import json
from pathlib import Path

import baseline
import judge
import make_demo


ROOT = Path(__file__).parent


def check_display(game, board, turn, total, history):
    rgb = game.image()
    assert type(rgb) is bytes and len(rgb) == 21 * 30 * 3

    def pixel(x, y):
        j = 3 * (21 * y + x)
        return rgb[j:j + 3].hex()

    def read(x, y):
        center = pixel(x, y)
        color = ['ff6961', 'ffd166', '40d6a0', '64adff'].index(center)
        mask = ''
        for row in range(y - 1, y + 2):
            for col in range(x - 1, x + 2):
                assert pixel(col, row) in (center, '101827')
                mask += str(int(pixel(col, row) == center))
        shape = ['111111111', '010111010', '101010101', '111010010'].index(mask)
        return hex(color * 4 + shape)[2:]

    assert read(2, 2) == board[0]
    for idx, bead in enumerate(board[1:]):
        r, c = divmod(idx, 4)
        x, y = 2 + 5 * c, 7 + 5 * r
        if bead == '-':
            assert pixel(x, y) == '101827'
        else:
            assert read(x, y) == bead
    assert pixel(17, 2) == ['596882', '53e4e4', 'ff9f48'][history]
    assert [pixel(x, 26) for x in range(2, 18)] == (
        ['f1f5ff'] * turn + ['36445b'] * (16 - turn))
    levels = ['36445b', '68829d', 'abc0db', 'f1f5ff']
    assert sum(2 * levels.index(pixel(x, 28)) for x in range(2, 18)) == total
    assert type(game.score) is int and game.score == (total * 25) // 24
    expected = 'won' if total >= 72 else 'lost'
    assert game.status == ('playing' if turn < 16 else expected)
    return rgb


def expect_invalid(game, action):
    before = (game.image(), game.score, game.status)
    try:
        game.step(action)
    except ValueError:
        pass
    else:
        raise AssertionError(action)
    assert before == (game.image(), game.score, game.status)


def play(seed, variant, policy):
    game = judge.make(seed, variant)
    key = game.case_id
    assert type(key) is str and len(key) == 17
    assert game.family == key[:9]
    try:
        game.case_id = ''
    except AttributeError:
        pass
    else:
        raise AssertionError('可改写实例标识')
    for start in (1, 5, 9, 13):
        colors = [int(b, 16) // 4 for b in key[start:start+4]]
        freqs = sorted(colors.count(i) for i in range(4))
        assert freqs == ([1, 1, 1, 1] if variant == 'standard' else [0, 0, 2, 2])
    for bad in (-1, 4, None, 1.0, '1', False, []):
        expect_invalid(game, bad)
    board, total, history = list(key), 0, 0
    for t in range(16):
        rgb = check_display(game, board, t, total, history)
        if policy == 'base':
            action, reason = baseline.decide(rgb)
            assert isinstance(reason, str) and reason
        elif policy == 'teacher':
            action = game.expert()
            assert action == game.expert()
        else:
            action = 0
        assert type(action) is int and 0 <= action <= 3
        assert rgb == game.image()
        col = action + 1
        if board[col] != '-':
            a, b = int(board[0], 16), int(board[col], 16)
            link = 0
            if a != b:
                if a // 4 == b // 4:
                    link = 1
                elif a % 4 == b % 4:
                    link = 2
            if link:
                total += 4 + 2 * (history != link)
            history = link
            board[0] = board[col]
            board[col::4] = board[col + 4::4] + ['-']
        game.step(action)
        assert (game.case_id, game.family) == (key, key[:9])
    check_display(game, board, 16, total, history)
    expect_invalid(game, 0)
    return key, game.score, game.status == 'won'


def main():
    task = json.loads((ROOT / 'task.json').read_text(encoding='utf-8'))
    assert (task['width'], task['height'], task['limit']) == (21, 30, 16)
    data = (ROOT / 'demo.json').read_bytes()
    rebuilt = json.dumps(make_demo.build(), separators=(',', ':')) + '\n'
    assert data == rebuilt.encode('ascii')
    demos = json.loads(data)
    assert len(demos) == 480
    seen = set()
    for i, demo in enumerate(demos):
        game = judge.make(-1000001 - i, 'standard')
        assert game.family == demo['family'] and game.family not in seen
        seen.add(game.family)
        assert len(demo['frames']) == 16
        for obs, a in demo['frames']:
            assert base64.b64decode(obs, validate=True) == game.image()
            assert a == game.expert()
            game.step(a)
        assert game.status in ('won', 'lost')
    print('demo', len(demos), 'families', len(seen), 'bytes', len(data))
    for variant in ('standard', 'stress'):
        scores = {'base': [], 'teacher': [], 'column0': []}
        for seed in range(100):
            reference = judge.make(seed, variant).case_id
            assert reference[:9] not in seen
            seen.add(reference[:9])
            for policy in scores:
                key, value, won = play(seed, variant, policy)
                assert key == reference
                scores[policy].append((value, won))
        for policy, result in scores.items():
            print(variant, policy, 'mean', sum(v for v, _ in result) / 100,
                  'won', sum(w for _, w in result), 'of 100')
    print('unique families', len(seen))


if __name__ == '__main__':
    main()
