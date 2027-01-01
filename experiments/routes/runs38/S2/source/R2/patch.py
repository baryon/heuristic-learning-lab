from pathlib import Path
src = Path('0/policy.py').read_text()
src = src.replace('接下来两次决策将看见的随机分值','三次随机揭示')
src = src.replace('def decide(rgb):',Path('2/info.py').read_text()+'\n\ndef decide(rgb):')
src = src.replace('    for a, d in _moves(cool):','    reuse = {}, {}, {}, {}\n    for a, d in _moves(cool):')
src = src.replace('        key = win,', '''        if n >= 6:
            value += _extra(d, frames[1:], n, stress, reuse)
        key = win,''')
Path('2/policy.py').write_text(src)
