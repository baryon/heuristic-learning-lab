"""Re-use the original builder with the new coefficient file."""
from pathlib import Path
import json
import sys

directory = Path(__file__).resolve().parent
sys.path.insert(0,str(directory.parent))
import build
from host import receipt,files,policy


def make():
    receipt("plan-v2")
    model = build.model
    try:
        build.model = lambda: [json.loads(s) for s in (directory/"model.jsonl").read_text().splitlines()][1:]
        source = build.compose()
        build.inference(source)
        build.keep(policy("v2"),source)
    finally:
        build.model = model
    receipt("train-preview",[directory/k for k in ("create.py","train.cpp","learn.py","training.json","model.jsonl","policy.py")])


if __name__=="__main__":
    make()
