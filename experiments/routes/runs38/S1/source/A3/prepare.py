from pathlib import Path
s=Path('../2/policy.py').read_text().replace('def _tail(', 'def _raw_tail(')
s=s.replace('def _known(',Path('correction.txt').read_text()+'\n\ndef _known(')
s=s.replace('三拍预告、两次条件积分与剩余得分分布','三拍预告、条件积分与信息收益估计')
Path('policy.py').write_text(s)
for name in ('check','validate','compare','paired','evaluate','blocks_check'):
    s=Path('../2/'+name+'.py').read_text()
    if name=='compare':
        s=s.replace("feedback0.json","feedback2.json").replace('"_distribution",','"_gains","_raw_tail","_distribution",')
    if name=='blocks_check':
        s=s.replace('policy._tail(', 'policy._raw_tail(')
    if name=='paired':
        s=s.replace('../0/policy','../2/policy').replace('"_distribution",','"_gains","_raw_tail","_distribution",').replace('            getattr(policy,key).cache_clear()','            getattr(policy,key).cache_clear()\n            if key in old: old[key].cache_clear()')
    Path(name+'.py').write_text(s)
