"""计数冷却图与可用机对应随机变量总数，不播放对局。"""
import time
import collections
states={(0,0,0,0)}
while True:
    add={tuple(i if a==i else max(0,c-1) for i,c in enumerate(s,1))
         for s in states for a in range(5) if not a or not s[a-1]}-states
    if not add: break
    states.update(add)
freq=collections.Counter(s.count(0) for s in states)
print(len(states),freq,sum(5**k*v for k,v in freq.items()),time.process_time())
