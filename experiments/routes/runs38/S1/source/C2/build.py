from pathlib import Path
p = Path('../0/policy.py').read_text()
part = Path('forecast.py').read_text()
p = p.replace('def choose(',part+'\n\ndef choose(').replace('    best_value = -1','    correction = adjustment(state,visible,remaining,stress) if remaining>5 else None\n    best_value = None').replace('        if value > best_value:', '''        if correction:
            value = value*Q*20000 + correction[a]*unit*DEN**2
        if best_value is None or value > best_value:''').replace('结合三拍预告、随后两拍分布与冷却代价比较期望总分','比较期望总分，估算后续预告带来的调度收益')
Path('policy.py').write_text(p)
