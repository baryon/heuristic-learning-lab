"""从父版取出相机转移、晚期计算和解码。"""
from pathlib import Path
src = Path('0/policy.py').read_text()
src = src[:src.index('def _mean')] + src[src.index('def _finish'):]
src = src.replace('    seen = {} if n == 5 else means','    seen = {}').replace('                    value = gain + _tail(n-5, cj, stress)','                    value = gain').replace('''                if n == 5:
                    val = _finish(offsets, need, stress)
                else:
                    val = (0, _mean(offsets, stress))''','''                val = _finish(offsets, need, stress)''').replace('    return (wins, total) if n == 5 else (0, total / 2500)','    return wins, total')
src = src.replace('    if n >= 5:', '''    if n > 5:
        return _prob(c, future, n, need, stress, columns, means), 0
    if n == 5:''')
src = src.replace("        key = win, round(value + current * scale, 9), current, -a", "        key = win, (value + current * scale if n <= 5 else 0), current, -a").replace("    why = '末段优先提高达标机会' if n <= 5 else '结合预告和冷却估算后续收益'", "    why = '考虑预告与达标机会'")
src = src.replace('def decide(rgb):',Path('1/risk.py').read_text()+'\n\ndef decide(rgb):')
Path('1/policy.py').write_text(src)
