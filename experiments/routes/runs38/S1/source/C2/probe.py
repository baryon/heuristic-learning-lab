"""记录未修正时的范围探测。failed.py 需与父版的冷却、尾值表共同运行。"""
import time
start = time.process_time()
from pathlib import Path
from functools import lru_cache
import policy as p
NEXT,tails = p.NEXT,p.tails
exec(Path('failed.py').read_text())
for stress in (0,1):
    a = forecast(stress)
    for h in range(2,DEPTH+1):
        d=[x for row in a[h].values() for x in memoryview(row.to_bytes(2048,'little')).cast('H')]
        print(h,min(d),max(d))
print('cpu',time.process_time()-start)
