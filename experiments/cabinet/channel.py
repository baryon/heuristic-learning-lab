"""One trusted policy source in a child process. No hidden state in the input."""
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
    mode = restrict()
    sys.addaudithook(audit)
    scope = {"__name__": "policy"}
    exec(code, scope)
    cls = scope[sys.argv[2]]
    print(mode, flush=True)
    read = sys.stdin.buffer.read
    send = sys.stdout.buffer.write
    while command := read(1):
        if command == b"!":
            policy = cls()
            continue
        x = command[0]
        t, left = read(2)
        guess, ask, z = policy.decide(x, t, left)
        if (type(guess) != int or guess not in range(5) or type(ask) != bool or
                (ask and not left) or type(z) != int or z not in range(5)):
            raise ValueError("decision")
        send(bytes([guess, ask, z]))
        sys.stdout.buffer.flush()
        probe, value = read(2)
        alarm = policy.observe(x, None if probe == 5 else probe, None if value == 5 else value)
        if type(alarm) != bool:
            raise ValueError("alarm")
        send(bytes([alarm]))
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    main()
