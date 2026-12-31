"""Worker for one submitted pure function. No equipment identity or rule is sent."""
import collections
import functools
import itertools
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                      ".agents/skills/learn-observable-task/scripts"))
from worker import restrict, audit


def main():
    code = compile(Path(sys.argv[1]).read_bytes(), "<policy>", "exec")
    restrict()
    sys.addaudithook(audit)
    scope = {"__name__":"policy"}
    exec(code, scope)
    pick, fixed = scope["decide"], scope["FIXED"]
    if not (type(fixed) is tuple and len(fixed)==2 and
            all(type(t) is str and len(t)==8 and set(t)<=set("01234") for t in fixed)):
        raise ValueError("fixed")
    print("".join(fixed), flush=True)
    for line in sys.stdin:
        a,b = line.strip().split("/")
        history = tuple(zip(map(int,a),map(int,b),strict=True))
        try:
            result = pick(history)
            if result is None:
                text = "-"
            elif type(result) is int and 0<=result<=4 and len(a)<16:
                text = str(result)
            elif (type(result) is str and len(result)==10 and
                  all(sorted(t)==list("01234") for t in (result[:5],result[5:]))):
                text = result
            else:
                text = "!"
        except Exception:
            text = "!"
        print(text, flush=True)


if __name__ == "__main__":
    main()
