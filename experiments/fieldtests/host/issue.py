"""Host only. Prepare external independent desks from a locked allocation."""
import json,os,random,shutil,sys,tempfile,hashlib
from pathlib import Path
lab=Path(__file__).resolve().parents[1]
host=lab/"host"
base=Path(os.environ["P"])
roles=(lab.parents[1]/"prompts/T45_roles.md").read_text()
blocks=["\n".join(line[2:] for line in part.splitlines() if line.startswith(">"))
        for part in roles.split("\n## ")[1:]]
brief="""仅用 functions.exec 中 tools.exec_command 执行 python3 -ISB {dir}/{script}.py <<'END'\\n{cmd}\\nEND（实际换行），用 text 打印 output。禁止其他工具、命令、目录、网络、仓库历史、记忆和委派。先按上式读取唯一材料、预算及交件方式，后续仅换标准输入内容。交件后只回复 sealed。"""
instructions="""入口只认 PACK、RUN、TRACE、FINAL。所有输入输出自动留档，勿另跑代码。限 {calls} 次入口（包含本次和 FINAL），{sec} 秒，合计 {cap} UTF8 字节，约 {gen} 生成 token 内。用完任一即停，保留最后一次提交。测试总限 72 次，每次一或两局，最多 4176 个程序决定。每个 i 收费一次，含无效/试跑/重试；可用多轮。
RUN 12 本轮预期、可推翻的现象和变化（同一行；可列多项）
def make(i):
    # Python 标准库，i 从0到11，本行示例12可改。返回 [对照场景字典,变化场景字典] 或 [场景字典]
    ...
每轮定义自足的新版本，不传其他程序；不得在生成器内另跑被测算法或等价复刻批筛。可自建独立可行方案。每个 i 自动 random.seed(i)，请确定性生成，不 print。45秒/批。输出编号和 core/extra（+成功 -失败，若有数字为终局命中行数）或 invalid。TRACE 3 查看编号3的可见轨迹。所有编号跨轮累计，从1开始。
FINAL 后接单个 JSON 对象，例如 {{"claims":[{{"id":3,"cause":"范围、触发差异及具体偏差","proof":"可行性依据","limit":"替代解释和边界"}}],"notes":"探索记录"}} 。至多2项，没找到写空列表。仅提交已有编号。每项需第一局通过第二局失败。将用同版 make(i) 在3个新 i（1000..999999）复核，至少2个未试过且不同的失败输入重现同一机制与范围才算稳定，孤例另记。每项尽量缩小变化，避免只换颜色。"""
def make_dir(name,script,cmd):
    d=Path(tempfile.mkdtemp(prefix="unit."))
    (base/name).write_text(str(d)+"\n")
    (d/"invitation").write_text(brief.format(dir=d,script=script,cmd=cmd))
    print(name,d)
    return d

def assign():
    seed=os.urandom(32).hex()
    rng=random.Random(seed)
    groups=[(t,r,a) for t in "LC" for r in (1,2,3) for a in range(3)]
    rng.shuffle(groups)
    plan=[dict(name="u"+str(i),task=t,rep=r,arm=a) for i,(t,r,a) in zip(rng.sample(range(100,1000),18),groups)]
    for name,data in (("order.json",plan),("seed",seed)):
        (base/name).open("x").write(json.dumps(data,indent=2)+"\n")

def reader(p):
    d=make_dir("r"+p["name"],"launch","print(open('brief').read(), open('contract.md').read())")
    for s in ("launch.py","cell.py"): shutil.copy(host/s,d)
    (d/"desk").mkdir()
    shutil.copy(lab/"tasks"/p["task"]/"contract.md",d/"desk")
    (d/"desk/brief").write_text("仅本次读取和一次写入。150秒，约500生成token，第二次用 open('interpretation.md','w').write(...) 交件，正文限900 UTF8字节，禁止其他操作。\n"+blocks[4])
    (d/"limits").write_text(json.dumps(dict(calls=2,seconds=150,output=4000)))

def developer(p):
    folder=lab/"tasks"/p["task"]
    d=make_dir(p["name"],"go","PACK")
    for s in ("bench.py","go.py","cell.py"): shutil.copy(host/s,d)
    for s in ("program.py","judge.py"): shutil.copy(folder/s,d)
    a=p["arm"]
    count=2 if a==1 else 0
    cfg=dict(calls=10-count,seconds=1800-75*count,bytes=80000-3000*count,pairs=72)
    (d/"config").write_text(json.dumps(cfg))
    pack=[blocks[2],blocks[[3,5,6][a]],instructions.format(calls=cfg["calls"],sec=cfg["seconds"],cap=cfg["bytes"],gen=6200-count*250)]
    if a==1:
        md=Path((base/("r"+p["name"])).read_text().strip())/"desk/interpretation.md"
        pack+=["附件",md.read_text()]
    for name in ("contract.md","visible.py","examples.json","demo.json"):
        data=(folder/name).read_text()
        if name.endswith("json"): data=json.dumps(json.loads(data),separators=(",",":"))
        pack.extend([name.replace("visible","program"),data])
    if p["task"]=="L":
        pack+=["demo 为各例的 [命中行数, 每步[测格,读数,控制,状态,目的]]。TRACE 逐步附模型、候选数、方向、事件、版本和说明。"]
    (d/"pack").write_text("\n\n".join(pack))
    assert (d/"pack").stat().st_size<30000

if __name__=="__main__":
    if sys.argv[1]=="draw": assign()
    for p in json.loads((base/"order.json").read_text()):
        if sys.argv[1]=="draw" and p["arm"]==1: reader(p)
        if sys.argv[1]=="issue": developer(p)
