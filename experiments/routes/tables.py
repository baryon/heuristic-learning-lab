"""Derive one reader-friendly table of methods, all primary & secondary contrasts and costs per repeat."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from metrics import *


def table(header,rows):
    def line(fields):
        return "| "+" | ".join(map(str,fields))+" |"
    return "\n".join([line(header),line(["---"]*len(header))]+[line(r) for r in rows])


def count_score(s,mode):
    return " / ".join(map(str,s["by"][mode]))


def duration(v):
    return "未知" if v is None else "%.3f"%v


def delay(x):
    return " / ".join("%.3f"%(n/1000) for n in x)


def render(i,s):
    decision = load(root(i)/"delivery.json")
    maxima = load(root(i)/"maxima.json")
    r = s["resources"]
    results = s["outcomes"]
    train = results["train"]
    by = results["blind"]
    a = [f"# {i} · {task(i).info['title']}",
         "[研究报告](../../../../docs/40-routes.zh-CN.md) · [主机记录](results/) · [交付决定](delivery.json) · [源程序与计划](source/)",
         "## 选定与实际交付",
         table(["组","首版","末位晋级或原始首版","验证选定","盲测准入","禁网验收","实际交付"],
               [[k,initial(k),parent_at(i,k,last(i,k)),x["selected"],x["admitted"],
                 "通过" if x["offline"]["ok"] else "失败",x["delivered"] or "交付失败"]
                for k,x in decision.items()]),
         "## 训练与确认",
         "训练各档及确认列为胜局 / 总分。训练压力 80 局、标准 20 局，确认压力另取 30 局。A0 和 R0 为同一首版。各次改写的相对差异见 [patches](patches/)。"]
    rows = []
    for v,d in train.items():
        if v==BASE:
            rows.append([v,"—",count_score(d,"stress"),count_score(d,"standard"),"—","—","—",d["errors"],"基线"])
            continue
        k,n=v
        parent = parent_at(i,k,int(n)-1) if n!="0" else BASE
        j = past(i,k,int(n))
        if n=="0":
            x=y="—"
            verdict = "首版"
            errors = d["errors"]
        else:
            confirm = results["check"+n]
            x,y = [count_score(confirm[p],"stress") for p in (parent,v)]
            verdict = "晋级" if j["promoted"] else "保留父版"
            errors = d["errors"]+confirm[v]["errors"]
        rows.append([f"[{v}](source/{v}/plan.md)",parent,count_score(d,"stress"),count_score(d,"standard"),
                     x,y,f'{d["all_us"][1]/1000:.3f}',errors,verdict+("，停止" if j["stop"] else "")])
    a.append(table(["版","父版","训练压力","训练标准","父版确认","新版确认","训练 P95 毫秒","故障","决定"],rows))
    a.extend(["## 验证","压力 80 局，标准 20 局。各档列为胜局 / 总分。",
              table(["版本","压力","标准","故障","符合运行门槛"],
                [[v,count_score(d,"stress"),count_score(d,"standard"),d["errors"],"是" if qualifies(d) else "否"]
                 for v,d in results["valid"].items()])])
    for m,title in zip(MODES,("压力","标准")):
        rows = []
        upper = [q for q,(mode,_,_) in zip(maxima["blind"],pairs(i,"blind")) if mode==m]
        possible = sum(q["possible"] for q in upper)
        a.extend([f"## {title}盲测",f"每版 300 局。达到胜线的上限为 {possible} 局。"+
                 ("测星上限使用尚未揭示的未来，仅作诊断。" if i[0]=="S" else "上限按开局可见信息计算。")])
        for v,d in by.items():
            wins,total=d["by"][m]
            stats_=[e for e in records(i,"blind",v) if e["variant"]==m]
            optimal=sum(e["score"]==q["score"] for e,q in zip(stats_,upper))
            gap=sum(q["score"] for q in upper)-total
            rows.append([v,wins,total,"%.2f"%(total/300),optimal,gap,possible-wins])
        a.append(table(["版本","胜局","总分","均分","达到最高分","距最高总分","上限可赢而未赢"],rows))
        rows = []
        for label,p in s["comparisons"].items():
            d = p[m]
            ci = d["interval"]
            rows.append([label,p["plus"]+" − "+p["minus"],d["gains"],d["losses"],d["net"],
                         "%.2f"%d["pp"],"[%.2f, %.2f]"%tuple(ci),d["points"],d["unchanged_points"],d["changed"]])
        a.extend(["胜率差和区间单位为百分点。不变局分差只计同胜或同负。最后一列统计动作串不同的开局。",
                  table(["比较","版本","翻胜","退步","净胜","差","配对 95% 区间","总分差","不变局分差","不同走法"],rows)])
        if i[0]=="I":
            match = load(root(i)/"diagnosis.json")[m]
            a.append(table(["版本","同动作 / 已执行步","一致率","动作有别但成功","示例（档内从 1 编号）"],
                           [[v,f'{d["hits"]} / {d["steps"]}',"%.2f%%"%(100*d["hits"]/max(d["steps"],1)),
                             d["success_different"],", ".join(str(x%300+1) for x in d["examples"])]
                            for v,d in match.items()]))
    a.extend(["## 开销","开发墙钟从启动算到交件，扣除主机评测等待。各轮单列，首版只执行一次。CPU 指记录到的开发脚本用时，测量缺口与试验细节见每个版本链接中的 notes。训练访问量按作者账本，人工查看材料不等于拟合。",
        table(["版本","路线","额外模拟步","训练访问","墙钟秒","CPU 秒","参数","权重字节","策略字节","成包字节"],
        [[f"[{v}](source/{v}/meta.json)",d["route"],d["sim"],d["visits"],duration(d["seconds"]),
          duration(d["cpu"]),d["weights"]["parameters"],d["weights"]["bytes"],d["source"],d["package"]] for v,d in r.items()]),
        table(["路径","含共用首版模拟步","训练访问","开发墙钟秒"],
            [[arm,sum(r[v]["sim"] for v in vs),sum(r[v]["visits"] for v in vs),duration(sum(r[v]["seconds"] for v in vs))]
             for arm,vs in s["paths"].items()]),
        "两档盲测合计。每个延迟格为 P50 / P95 毫秒。峰值是工作进程 VmHWM 最大值。候选包体为按原打包器实际构建的字节数，不含独立题包。",
        table(["版本","冷启动","首步","后续步","全部步","峰值 KiB","故障","策略字节","权重字节","成包字节"],
            [[v,*[delay(d[k]) for k in ("cold_us","first_us","later_us","all_us")],d["peak_kib"],d["errors"],
              src(i,v).stat().st_size,weights(i,v)["bytes"],package_size(i,v)] for v,d in by.items()])])
    if i[0]=="S":
        a.extend(["## 早期动作的条件续局",
            "每行固定一个训练前缀及已看见的三拍，两个动作之后均按基线行动。列中胜局来自该前缀同一组 256 个独立未来。样本单位为前缀。",
            table(["压力训练编号（从 1 起）","第几拍","基线动作","A 动作","原动作胜局","替代动作胜局","差（百分点）"],
                  [[r["train"]+1,r["turn"],*r["actions"],r["old"],r["new"],"%.2f"%r["pp"]]
                   for r in load(root(i)/"prefix.json")])])
    return "\n\n".join(a)+"\n"


def publish(record=False):
    for i,s in load(ROOT/"summary.json")["studies"].items():
        doc = render(i,s)
        path = root(i)/"data.md"
        if record:
            keep(path,doc.encode())
        check(path.read_text()==doc,path)


if __name__=="__main__":
    publish("--record" in sys.argv)
