"""在本文件所在目录内确定性重建固定的一批示范。"""

import base64
import json
from pathlib import Path

import judge


def build():
    episodes = []
    seen = set()
    for i in range(480):
        game = judge.make(-1000001 - i, 'standard')
        if game.family in seen:
            raise ValueError('示范族重复')
        seen.add(game.family)
        frames = []
        while game.status == 'playing':
            obs = base64.b64encode(game.image()).decode('ascii')
            action = game.expert()
            frames.append([obs, action])
            game.step(action)
        episodes.append({'family': game.family, 'frames': frames})
    return episodes


if __name__ == '__main__':
    path = Path(__file__).with_name('demo.json')
    data = json.dumps(build(), separators=(',', ':'))
    path.write_bytes((data + '\n').encode('ascii'))
