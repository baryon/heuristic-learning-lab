import time,math
start=time.process_time()
ns={'math':math}
exec(open('0/policy.py').read(),ns)
tables=ns['compatible']({})
print('combinations',len(tables),'unique',len(set(tables)),'CPU',time.process_time()-start)
