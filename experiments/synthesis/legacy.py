"""Frozen T17 reference family, also runnable from the personal folders."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE if (HERE/"unlabeled").is_dir() else HERE.parent
sys.path[:0] = [str(BASE/"unlabeled"),str(BASE/"extension")]
from run import program
from fixed import FIXED, static

_b = program("B")[2].__globals__
_c = program("C")[2].__globals__
B = _b["_models"] + _b["_refined"]
C = _c["_ruleset"]
OFFSET = len(B) + len(C)
COUNT = OFFSET + len(FIXED)


def read(i,tape):
    if not 0<=i<COUNT:
        raise ValueError(i)
    if i<len(B):
        return _b["_roll"](B[i],tape)
    if i<OFFSET:
        return _c["_run"](C[i-len(B)],tape)
    return static(tape,FIXED[i-OFFSET])


def survivors(rows):
    ids = list(range(COUNT))
    for t,y in rows:
        ids = [i for i in ids if read(i,t)==y]
        if not ids:
            break
    return ids
