"""Role-specific read packets and a fresh disposable review machine per call."""
from pathlib import Path
import base64
import gzip
import json
import os
import shutil
import sys
import tempfile
import time
import zlib

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from pairs import persist, encode, read, exclusive, digest, boot
from control import DESIGN
from audit import evidence
from metrics import signals

GUIDANCE="""你是独立匿名复核员。本目录只含你的题面和证据，不读取其他来源。请评估每项假设能否解释同一失败，指出最早可观察的行为分歧、可能替代解释和证据边界。原对为 0，另有三对独立输入。每对的 ac、bc 是待测对照和变例，aw、bw 为同一可见接口与预算的可行性见证。给定 3 次冷启动结果，必须同程序同输入类别一致、终止跨度不超 100 ms，待测对照成功而变例同类失败，见证两侧都成功，才记 eligible。单次复现不等于同一原因。仅当原对与至少两新对合格且支持同一因果条件与行为偏差才判 stable。缺证、异因或替代解释无法区分记 uncertain。分析可支持的最窄机制，注明哪些不能断言。多项近似时明确合并建议。不要查看历史研究，不评来源新旧。
每项 evidence*.json 包含去身份的主张与替代解释、每对输入、首次分歧（0 起帧）、轮速、抽样位置、终局和重复统计。poses 每行是步、x、y、航向和已过检查点数。完整首次待测轮速和视野特征在 tape 文件里，用 json.loads(zlib.decompress(base64.b64decode(open('tape').read())))，按项、对、ac/bc、帧索引。各帧为两最近亮点列（缺失为 null）、两轮速、55 行全部亮点范围、55 行红色候选区间（红通道超过65且大于另两通道最大值的1.6倍，辅助线索）。请自行复核。最后用中文 verdict.md 逐项列出裁决、符合的对号、解释及限制。"""
MATCH="""你是后置来源匹配员。实际因果与稳定性已由匿名评审锁定，不能改判。只按收到的证据目录与裁决比对先前已知来源。按触发条件、输入到动作的首个异常行为和后果去重，区分有实证的旧缺陷、历史代码特征所提示的风险和这一次发现的现象。资料不支持时列不确定。无论过去是否记录，全部本次公开触发机制与近似变体必须从未来隐藏命中中排除。不得推断隐藏成绩或对外宣称首次发现。请在 verdict.md 用中文给出逐项匹配结果、依据、边界、应合并与排除的范围。"""
NOTICE="""
每次入口使用新 Linux 客体，只有 verdict.md、notes.md 会继承。最多 10 次，600 秒，每次 22 秒、返回 14000 字符。最后写 verdict.md 并单独 print("SEAL") 确认封存，随后只回复 sealed。"""


def orange(raw,i):
    start=i*57600+55*480
    strip=raw[start:start+480]
    return [j for j in range(160) if strip[3*j]>65 and strip[3*j]>1.6*max(strip[3*j+1:3*j+3])]


def anonymous(k,results,folder):
    from qualify import ranges
    packet={"brief":GUIDANCE+NOTICE,"contract.md":(DESIGN/f"families/{k}/contract.md").read_text(),
            "driver.py":(DESIGN/"drivers/candidate.py").read_text()}
    tapes={}
    for label,report in results["claims"].items():
        if label[0]!=k:
            continue
        ident="case"+label[1]
        tapes[ident]={}
        for i,x in report["pairs"].items():
            if "first_run" not in x:
                continue
            tape=tapes[ident][i]={}
            for q,info in x["first_run"].items():
                tag=info.pop("tag")
                if q.endswith("c"):
                    r=read(folder/(tag+".json"))
                    data=evidence(folder,r)
                    tape[q]=[[row[3],[round(v,5) for v in row[5]],[[b[0],b[-1]] for b in ranges(row[2])],
                              [[b[0],b[-1]] for b in ranges(orange(data["rgb.raw"],index))]]
                             for index,row in enumerate(signals(data))]
        packet["evidence"+label[1]+".json"]=encode(report)
    # A matched public intervention is admissible as secondary evidence only.
    # These comparisons are never added to the number of fresh replications.
    if k=="V":
        packet["aux.json"]=encode(read(HERE/"cross.json"))
        packet["brief"]+="\naux.json 是公开开发材料中仅相差一条标线的全部对照。独立复核次数不得计入这种事后对照。"
    else:
        packet["brief"]+="\nimpact.json 给出变例首次重跑末步的接触桩索引，从零计，按输入数组顺序。"
        packet["impact.json"]=encode({label:{i:json.loads(evidence(folder,
                       read(folder/f"{k}{label[-1]}-{i}-bc1.json"))["ticks.jsonl"].splitlines()[-1])[7:9]
                       for i in data} for label,data in tapes.items()})
    assert tapes
    packet["tape"]=base64.b64encode(zlib.compress(encode(tapes).encode(),9)).decode()
    return packet


def launch(pool,vm,role):
    if role in ("G","V"):
        packet=anonymous(role,read(pool/(role+"-review.json")),HERE/"confirm/runs")
    else:
        assert role=="match"
        packet={"brief":MATCH+NOTICE,"sources.md":(HERE/"known.md").read_text()}
        for d in sorted((HERE/"review").iterdir()):
            if d.is_dir() and d.name in ("V","G"):
                packet["review-"+d.name+".md"]=(d/"verdict.md").read_text()
    assert len(encode(packet).encode())<360000
    mark=pool/("court-"+role)
    assert not mark.exists()
    d=Path(tempfile.mkdtemp(prefix="panel-",dir="/tmp"))
    mark.write_text(str(d))
    persist(d/"packet.json",packet)
    (d/"vm").write_text(str(vm))
    (d/"enter.py").write_text("import os\nos.chdir("+repr(str(d))+")\nos.execv('/usr/bin/python3',"+
        repr(["python3","-ISB",str(HERE/"court.py"),"enter",str(d)])+")\n")
    (d/"invitation").write_text("""独立角色，不继承也不查历史、目录、记忆或其他来源。仅准用 functions.exec 的 tools.exec_command 运行以下命令并打印 output，后续仅更换标准输入，不使用其他入口、网络或委派。请按 brief 执行。
python3 -ISB """+str(d)+"""/enter.py <<'END'
print(open("brief").read())
END""")
    print((d/"invitation").read_text(),len(encode(packet).encode()))


def enter(d):
    with exclusive(d/"lock"):
        calls=sorted(d.glob("call-*.json"))
        if len(calls)>=10 or (d/"closed").exists():
            print("closed")
            return
        start=time.time()
        if calls and start-read(calls[0])["start"]>600:
            print("timeout")
            return
        files=read(d/"packet.json")
        if calls:
            files.update(read(calls[-1])["work"])
        code=sys.stdin.read(40000)
        log=d/f"call-{len(calls):02d}.json"
        rec=dict(start=start,code=code,sent=digest(files))
        persist(log,rec)
        reply=boot(Path((d/"vm").read_text()),files,code)
        rec.update(witness=reply["witness"],log=reply["log"],end=time.time(),
                   work={k:v for k,v in reply["files"].items() if k in ("verdict.md","notes.md")})
        persist(log,rec)
        print(reply["log"])
        if reply["log"].strip()=="SEAL" and rec["work"].get("verdict.md","").strip():
            (d/"closed").touch()


def seal(pool,role):
    d=Path((pool/("court-"+role)).read_text())
    assert (d/"closed").exists()
    dest=HERE/"review"/role
    dest.mkdir(parents=True)
    raw={p.name:p.read_text() for p in sorted(d.glob("*.json"))}
    raw["invitation"]=(d/"invitation").read_text()
    v=read(sorted(d.glob("call-*.json"))[-1])["work"]["verdict.md"]
    (dest/"verdict.md").write_text("\n".join(line.rstrip() for line in v.rstrip().splitlines())+"\n")
    (dest/"archive.json.gz").write_bytes(gzip.compress(encode(raw).encode(),mtime=0))
    print(role,digest(raw))


if __name__=="__main__":
    mode=sys.argv[1]
    if mode=="enter":
        enter(Path(sys.argv[2]))
    elif mode=="launch":
        launch(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4])
    elif mode=="seal":
        seal(Path(sys.argv[2]),sys.argv[3])
