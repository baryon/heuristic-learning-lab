"""One isolated Python interpreter per trusted source, one instance per stream."""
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
    code = compile(Path(sys.argv[1]).read_bytes(), "<policy>", "exec")
    mode = restrict()
    sys.addaudithook(audit)
    scope = {"__name__": "policy"}
    exec(code, scope)
    cls = scope[sys.argv[2]]
    print(mode, flush=True)
    source = sys.stdin.buffer
    while data := source.read(1):
        if data == b"!":
            policy = cls()
            continue
        x = tuple(z-48 for z in data+source.read(3))
        choice = policy.act(x)
        if type(choice) is not int or choice not in range(4):
            raise ValueError("invalid action")
        print(choice, flush=True)
        y = int(source.read(1))
        alarm = policy.observe(x, y)
        if type(alarm) is not bool:
            raise ValueError("invalid alarm")
        print(int(alarm), flush=True)


if __name__ == "__main__":
    main()
