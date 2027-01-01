"""基线诊断。只汇总，不保存局面或动作。"""
from time import process_time
t = process_time()
import json
from base64 import b64decode
from collections import Counter

def hits(frame):
    x = b64decode(frame[0])
    return sum(x[i] == 255 and x[i+30] == 70
               for row in range(0,240,60) for i in range(row,row+30,3))

games = json.load(open('base.json'))['games']
out = {}
for g in games:
    c = out.setdefault(g['variant'],Counter())
    c['n'] += 1
    c[g['status']] += 1
    c['score'] += g['score']
    seq = [hits(f) for f in g['frames']]
    c['peaked_higher'] += 100*max(seq)//12 > g['score']
    c['lost_win'] += max(seq) >= 11 and g['score']<91
    c['decreases'] += sum(b < a for a,b in zip(seq,seq[1:]))
    c['near'] += 75<=g['score']<91
print(out)
print('cpu',process_time()-t)
