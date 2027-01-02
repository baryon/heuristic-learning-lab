"""Inspect immutable dossiers, submissions, or one attempt without executing its generator."""
import json,sys
from records import load,contents,lab,data
from bench import Bench

def show(name,arg=None):
    files=load(name)
    if not arg:
        for path,v in files.items():
            print(path,v["time"],len(v["text"].encode()),v["sha"])
    elif arg.isdigit():
        plan=json.loads((data/"order.json").read_text())
        t=next(p["task"] for p in plan if p["name"]==name)
        intent=contents(files,"log/"+arg+".intent")
        print(files[f"log/b{intent['batch']}/in"]["text"])
        print(intent)
        scenes=contents(files,"log/"+arg+".pair")
        print(json.dumps(scenes,ensure_ascii=False))
        print(json.dumps(Bench(lab/"tasks"/t).check(scenes),ensure_ascii=False))
    else:
        print(files[arg]["text"])

if __name__=="__main__": show(*sys.argv[1:])
