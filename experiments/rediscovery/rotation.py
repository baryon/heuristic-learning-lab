"""Post hoc check of the information supplied by fixed T21 rotations."""
from collections import Counter
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from explanations import CAPS
from stages import KINDS,TOOLS,read
from mechanism import probe


def signature(k):
    return tuple(read(probe(x),k) for x in TOOLS)


def table():
    freq = Counter(map(signature,CAPS))
    known = {k:signature(k) for k in KINDS}
    return known,freq


if __name__=="__main__":
    observations,counts = table()
    for n in range(1,6):
        patterns = Counter(v[:n] for v in observations.values())
        print(n,"rotation probes",len(patterns),"patterns",sum(v==1 for v in patterns.values()),
              "unique settings")
    print("among 6^5 cap vectors",Counter(counts[s] for s in observations.values()))
