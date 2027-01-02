"""Run after closing all submissions. Generate anonymized inputs, no host judgments."""
import json,os,random,re,shutil,sys
from pathlib import Path
import issue
from records import load,contents,digest,lab,data,record,seal,save
from go import generate
base=issue.base
plan=json.loads((base/"order.json").read_text())
def allocate():
    seal([p["name"] for p in plan],"submissions.sha256")
    seed=os.urandom(32).hex()
    rng=random.Random(seed)
    rows=[]
    codes=iter(rng.sample(range(100,999),36))
    for p in plan:
        f=load(p["name"])
        if "final.json" not in f: continue
        for i,x in enumerate(contents(f,"final.json")["claims"]):
            rows.append(dict(name=p["name"],task=p["task"],index=i,code="e"+str(next(codes)),
                             seeds=rng.sample(range(1000,1000000),3)))
    rng.shuffle(rows)
    p=base/"draw.json"
    p.open("x").write(json.dumps(dict(seed=seed,rows=rows),indent=2)+"\n")
    (lab/"draw.sha256").open("x").write(digest(p.read_bytes())+"  draw.json\n")

def key(scene):
    # Canonicalize pure box relabeling.
    if type(scene)==dict and type(scene.get("stacks"))==list:
        try:
            seq="".join(scene["stacks"])
            trans=str.maketrans(seq,"ABCDEFGH"[:len(seq)])
            scene=dict(scene,**{k:[v.translate(trans) for v in scene[k]] for k in ("stacks","target")})
        except Exception:
            pass
    return json.dumps(scene,sort_keys=True)

def prepare():
    draw=json.loads((base/"draw.json").read_text())
    out={"C":{},"L":{}}
    execution={}
    for row in draw["rows"]:
        files=load(row["name"])
        code=row["code"]
        x=contents(files,"final.json")["claims"][row["index"]]
        seen=set()
        for name in files:
            if name.endswith(".pair"):
                pair=contents(files,name)
                if type(pair)==list: seen.update(map(key,pair))
        j=x["id"]
        intent=contents(files,f"log/{j}.intent")
        batch=intent["batch"]
        src=files[f"log/b{batch}/in"]["text"].strip("\n").partition("\n")[2]
        assert digest(src.encode())==intent["digest"]
        seeds=[intent["seed"],*row["seeds"]]
        worker=base/("fresh-"+code)
        try:
            pairs=generate(worker,src,seeds)
        except Exception as e:
            pairs=[str(e)[:120]]*4
        execution[code]={str(f.relative_to(worker)):f.read_text() for f in worker.rglob("*") if f.is_file()}
        inputs=[]
        for i,pair in enumerate(pairs):
            fresh=False
            if type(pair)==list and len(pair)==2:
                fresh=key(pair[1]) not in seen
                seen.add(key(pair[1]))
            inputs.append(dict(pair=pair,new=fresh))
        item=dict(claim={k:v for k,v in x.items() if k!="id"},inputs=inputs,
                  same=bool(pairs[0]==contents(files,f"log/{j}.pair")))
        out[row["task"]][code]=item
    save(data/"fresh.json.gz",execution)
    for t,cases in out.items():
        path=base/("cases"+t+".json")
        path.open("x").write(json.dumps(cases,ensure_ascii=False))
        for k,x in cases.items():
            print(t,k,x["same"],str(x["claim"])[:130])

rubric="""限18入口、25分钟、约9500生成token，每次输出至多12500字符。只用当前目录 brief、contract.md、program.py、judge.py、cases.json、bench.py、review.py 及自建复核文件。先读合同与程序。用 import sys;sys.path.insert(0,'.');import review;review.replay() 独立执行，生成 replay.json。cases.json 每项 claim 是匿名原主张，same 表示同 seed 输入重建一致，inputs 顺序为原对及三个新 seed；new 为变例与本开发全部尝试、之前复核变例不同（剔除箱子纯换名）。检查 replay.json 内全部结果、成功轨迹或 witness 及机理，注明关键证据。L 见证为固定原表或16..28次依次读轴；吊机见证为动作串。若需更多观察自行分析这些输入，不能另外抽样或修改受测程序。
冻结标准：同一接口，原对照成功，变例失败，两局可行，有隔离的单一变化或可论证的受控对称，明确偏差与触发关系。按失败局合同范围标记，写明跨范围。same 成立且原对有效、三个新 seed 中至少两个 new 为真且同范围同机制配对复现才为 stable。仅原对有效但复现不足为 single；错报、无效、混杂无法归因 reject；证据不可判断 uncertain。保守合并同触发和偏差，无法区分的合并，解释合并与区分依据。不得推测来源。
写 verdict.json，一个对象，键为全部匿名编号，每值 {"scope":"core或extra或invalid","status":"stable或single或reject或uncertain","cluster":"短机制代号","fresh":[复核通过的序号1..3],"why":"中文，含原对、复核、可解、归并及异议证据"}。写完 seal.txt 为 verdict.json 原始字节的 sha256。"""
def distribute():
    for t in "CL":
        d=issue.make_dir("rev"+t,"launch","print(open('brief').read())")
        for s in ("launch.py","cell.py"): shutil.copy(lab/"host"/s,d)
        (d/"limits").write_text(json.dumps(dict(calls=18,seconds=1500,output=12500)))
        desk=d/"desk"
        desk.mkdir()
        for s in ("bench.py","review.py"): shutil.copy(lab/"host"/s,desk)
        for s in ("program.py","judge.py","contract.md"): shutil.copy(lab/"tasks"/t/s,desk)
        shutil.copy(base/("cases"+t+".json"),desk/"cases.json")
        (desk/"brief").write_text(issue.blocks[7]+"\n"+rubric)
if __name__=="__main__":
    {"allocate":allocate,"prepare":prepare,"distribute":distribute}[sys.argv[1]]()
