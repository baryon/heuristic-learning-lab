"""Run one trusted submission. Hidden equipment and schedules stay in the parent."""
import collections
import functools
import itertools
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] /
                       ".agents/skills/learn-observable-task/scripts"))
from worker import audit, restrict


def main():
    code = compile(Path(sys.argv[1]).read_bytes(), "<policy>", "exec")
    mode = restrict()
    sys.addaudithook(audit)
    scope = {"__name__": "policy"}
    exec(code, scope)
    cls = scope["Policy"]
    print(mode, flush=True)
    receive = sys.stdin.buffer.read
    while command := receive(1):
        if command == b"!":
            policy = cls(receive(1)==b"1")
            continue
        x = tuple(v-48 for v in command+receive(3))
        t, left = receive(2)
        choice, suggest, z = policy.decide(x,t,left)
        if (type(choice)!=int or choice not in range(4) or type(suggest)!=bool or
                (suggest and not left) or type(z)!=tuple or len(z)!=4 or
                any(type(v)!=int or v not in range(4) for v in z)):
            raise ValueError("invalid decision")
        print(choice,int(suggest),*z,sep="",flush=True)
        queried, value = receive(2)
        alarm = policy.observe(x,z if queried else None,value if value<4 else None)
        if type(alarm)!=bool:
            raise ValueError("invalid alarm")
        print(int(alarm),flush=True)


if __name__=="__main__":
    main()
