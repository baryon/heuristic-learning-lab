from pathlib import Path
source=Path('../0/policy.py').read_text()
source=source[:source.index('@lru_cache(None)\ndef _tail')]+Path('tail.txt').read_text()+'\n\n'+source[source.index('def _known'):]
source=source[:source.index('def decide')]+Path('../1/revision.txt').read_text()+'\n\n'+Path('../1/policy.py').read_text().split('\ndef decide')[1].join(['def decide',''])
source=source[:source.index('    # 看不见的')]+'    # 余下的分布由两拍分块积分得到。\n'+source[source.index('    threshold'):].replace(' and left <= 8','')
Path('policy.py').write_text(source.replace('三拍预告和第四拍的条件规划','三拍预告、两次条件积分与剩余得分分布'))
s=Path('policy.py').read_text().replace('import itertools\n','')
Path('policy.py').write_text('import itertools\n'+s)
