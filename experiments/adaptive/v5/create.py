from pathlib import Path

root = Path(__file__).resolve().parents[1]



def transform(text):
    header = "    best=None\n    cache={}"
    evaluated = "            if best is None or t>best:"
    end = '    return act,"联合前瞻'
    for key in (header,evaluated,end):
        assert text.count(key)==1
    text = text.replace(header,header+"\n    ready = []")
    text = text.replace(evaluated,"""            if n>2 and action<4 and c[today[action//2][0]]==1:
                ready.append((t,action))
"""+evaluated)
    return text.replace(end,"""    if ready:
        value,immediate = max(ready,key=lambda pair:pair[0])
        if best-value<=0.5*3969:
            act=immediate
"""+end)


if __name__=="__main__":
    p = root/"v5/policy.py"
    src = transform((root/"v3/policy.py").read_text())
    if not p.exists():
        p.write_text(src)
    assert p.read_text()==src
