"""只检查文件约定、机械一致性和响应面的非退化条件。"""

import json
import re
from collections import Counter
from itertools import product
from pathlib import Path

from private import laws


def overlap(left, other, width):
    """取两个等宽区间的交长。"""
    return max(0, min(left + width, other + width) - max(left, other))


def reference():
    for d, s, a, b, u, v in product(
        range(-3, 4), range(3, 10), range(3, 7), range(3, 7), range(1, 4), range(1, 4)
    ):
        rows = []
        for x in range(7):
            row = []
            for y in range(7):
                top = overlap(u * x, u * (y - d), a)
                bottom = overlap(-v * x, v * (y - s), b)
                row.append(min(9, top + bottom))
            rows.append(row)
        if any(len(set(row)) == 1 for row in rows):
            continue
        if all(row == sorted(row) or row == sorted(row, reverse=True) for row in rows):
            continue
        yield tuple(value for row in rows for value in row)


def main():
    public = json.loads(Path(__file__).with_name("public.json").read_text(encoding="utf-8"))
    assert set(public) == {"id", "title", "description"}
    assert re.fullmatch("[a-z]+(-[a-z]+)*", public["id"])
    assert all(isinstance(value, str) and value.strip() for value in public.values())

    tables = set()
    descriptions = set()
    histograms = [Counter() for _ in range(49)]
    for (description, table), ref, repeat in zip(laws(), reference(), laws(), strict=True):
        assert (description, table) == repeat
        assert type(description) is str and description and description not in descriptions
        assert type(table) is tuple and len(table) == 49 and table not in tables
        assert all(type(n) is int and 0 <= n <= 9 for n in table)
        assert table == ref
        # 至少一处调节 y 对亮度的影响随 x 不同而变化。
        assert any(table[7*x + y] - table[7*x] != table[y] - table[0]
                   for x in range(1, 7) for y in range(1, 7))
        tables.add(table)
        descriptions.add(description)
        for counts, n in zip(histograms, table):
            counts[n] += 1
    assert 4096 <= len(tables) == 6533 <= 32768
    # 比较位置的读数分组大小，忽略亮度标签本身。
    assert len({tuple(sorted(h.values())) for h in histograms}) > 1
    print(f"通过检查，共 {len(tables)} 台，{len(tables) * 49} 个读数。")


if __name__ == "__main__":
    main()
