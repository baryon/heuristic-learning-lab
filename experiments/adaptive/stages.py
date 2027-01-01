"""Isolate the archived T36 metrics module from the older G0 module of that name."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import choose as study

# study.compare_runs remains bound. The old split reader imports G0's metrics.
sys.modules.pop("metrics")


if __name__=="__main__":
    study.receipt("launcher",[study.ROOT/"stages.py"])
    study.choose()
    if "--blind" in sys.argv:
        study.run("blind",study.load(study.FREEZE)["blind"])
        doc = study.deliver()
        study.record("delivery",study.DELIVERY,doc,[study.policy(doc["release"])])
        print(doc)
