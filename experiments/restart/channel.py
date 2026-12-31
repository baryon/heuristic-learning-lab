"""One trusted monitor per worker, freshly initialized per device."""
import collections
import functools
import itertools
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[2] /
                     ".agents/skills/learn-observable-task/scripts"))
from worker import restrict, audit


def main():
    codes = [compile(Path(p).read_bytes(),"<policy>","exec") for p in sys.argv[1:]]
    restrict()
    sys.addaudithook(audit)
    scope = {"__name__":"policy"}
    for code in codes:
        exec(code,scope)
    cls = scope["Monitor"]
    print("ready",flush=True)
    for line in sys.stdin:
        try:
            if line.startswith("!"):
                policy = cls(line[1:].strip())
                output = "ok"
            else:
                day,tape,slots,a,b,left = line.strip().split("/")
                history = tuple(zip(map(int,a),map(int,b),strict=True))
                value = policy.act(int(day),tape,slots,history,int(left))
                if type(value) is int and value in range(5) and int(left)>0 and len(a)<16:
                    output = str(value)
                elif (type(value) is str and len(value)==10 and
                      all(sorted(s)==list("01234") for s in (value[:5],value[5:]))):
                    output = value
                else:
                    output = "!"
        except Exception:
            output = "!"
        print(output,flush=True)


if __name__ == "__main__":
    main()
