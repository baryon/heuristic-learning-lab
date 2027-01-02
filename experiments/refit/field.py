"""Guest helper. The host owns the authoritative journal and validates every request."""
import json


def state():
    with open("journal.json") as f:
        return json.load(f)


def play(p,prediction):
    return dict(p=p,prediction=prediction)


def send(op,belief,why,tests):
    with open("request.json","x") as f:
        json.dump(dict(op=op,belief=belief,why=why,tests=tests),f,ensure_ascii=False)


def lock(hypothesis,tests=()):
    send("lock","unsure",hypothesis,tests)


def ask(tests,belief,why):
    send("ask",belief,why,tests)


def close(belief,why,tests=()):
    send("close",belief,why,tests)
