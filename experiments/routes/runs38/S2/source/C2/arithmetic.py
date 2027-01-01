"""两拍分值全知时，交换性简化公式对照一般积分。另检查更长尾段单调性。"""
import time
s=time.process_time()
import policy
for stress in (False,True):
    for a in range(5):
        for b in range(5-a):
            state=(0,)*a+(1,)*b+(2,)*(4-a-b)
            assert policy.mean(state,2,stress)==policy.weighted_pair(state,2,0,stress)
            for need in (1,4,5,6,9,10):
                assert policy.goal(state,2,need,stress)==policy.weighted_pair(state,2,need,stress)
    for n in (3,4):
        for state in ((0,0,1,3), (1,1,3,0)):
            values=[policy.goal(state,n,k,stress) for k in range(5*n+2)]
            assert values==sorted(values,reverse=True)
print('cpu',time.process_time()-s)
