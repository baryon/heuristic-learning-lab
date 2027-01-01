from pathlib import Path

root = Path(__file__).resolve().parents[1]
before = """    r=e(w,c,s)
    return lambda g:r+g"""
after = """    import math
    r=e(w,c,s)
    scale=3*math.sqrt(2*(n-1))
    def utility(g):
        total=r+g
        return total+150*math.erfc((80.5-total)/scale)
    return utility"""


def transform(text):
    assert text.count(before)==1
    return text.replace(before,after)


if __name__=="__main__":
    p = root/"v1/policy.py"
    src = transform((root/"v0/policy.py").read_text())
    if not p.exists():
        p.write_text(src)
    assert p.read_text()==src
