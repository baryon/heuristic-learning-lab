from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import host

if __name__=="__main__":
    host.start()
    host.run("train",["g0"])
