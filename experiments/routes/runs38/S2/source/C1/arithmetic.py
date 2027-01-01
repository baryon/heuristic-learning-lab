"""对合成的局部状态枚举第四拍，用原版单次揭晓逐项检查第五拍积分。"""
import time
s=time.process_time()
import policy
import itertools
p={}
exec(open('../0/policy.py').read(), p)
for stress in (False,True):
    for tail in (0, 1, 4, 5, 16-1):
        choices=tuple((state,6+(0,3,1,2,4)[a]) for a,state in policy.moves((0,2,1,0)))
        need=15+4*tail
        out=policy.envelope(choices,tail,need,stress,tail<=4)
        for i,v in enumerate(itertools.product(range(1,6),repeat=4)):
            values=(0,)+v
            paths={}
            for state,score in choices:
                for act,after in policy.moves(state):
                    paths[after]=max(paths.get(after,-1),score+values[act])
            assert p['reveal'](paths,tail,need,stress)==out[i]
print('cpu',time.process_time()-s)
