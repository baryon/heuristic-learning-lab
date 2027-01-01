"""验证不确定区间的积分质量、均值及概率上下界。"""
import time
start=time.process_time()
import policy
for stress in (False,True):
    for n in range(16):
        weights=policy._gains(stress,n)
        total=sum(weights)
        unit=policy._UNIT[n]
        assert total>0 and min(weights)>=0
        if n<=2:
            assert weights==(1,)
        else:
            spread=n*policy._distribution(stress,(0,)*4,1)[1]*policy._UNIT[n-1]-policy._distribution(stress,(0,)*4,n)[1]
            assert sum(i*w for i,w in enumerate(weights))*2*unit==spread*total
        for state in ((0,0,0,0),(1,0,1,0),(0,2,2,0),(1,1,1,1)):
            last=unit*total
            for target in range(5*n+2):
                v,e=policy._tail(stress,state,n,target)
                base,ref=policy._raw_tail(stress,state,n,target)
                assert 0<=total*base<=v<=last and e==ref
                last=v
            assert last==0
print('ok cpu',time.process_time()-start)
