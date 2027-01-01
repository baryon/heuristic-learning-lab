# Reuse parent core
from pathlib import Path
s=Path('../0/policy.py').read_text()
prefix=s[:s.index('def decide')].replace('三拍预告和第四拍的条件规划','三拍预告与两层随机揭晓的条件规划')
suffix=s[s.index('def decide'):]
suffix=suffix[:suffix.index('    best = None')] + '''    if left >= 5:
        action = _plan(stress, state, values, left-5, threshold)
    else:
''' + ''.join('    '+line for line in suffix[suffix.index('    best = None'):suffix.index('    if action == 0')].splitlines(True)) + suffix[suffix.index('    if action == 0'):]
Path('policy.py').write_text(prefix+"\n"+Path('revision.txt').read_text()+"\n\n"+suffix)
