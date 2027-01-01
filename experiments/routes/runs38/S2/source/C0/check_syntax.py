"""从指派目录运行。"""
import time
s=time.process_time()
compile(open('0/policy.py').read(),'policy.py','exec')
print('cpu',time.process_time()-s)
