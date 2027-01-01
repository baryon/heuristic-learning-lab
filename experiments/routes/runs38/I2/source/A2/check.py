"""运行方式为 python3 -B 2/check.py，仅报汇总。"""
import time
start_cpu = time.process_time()
import base64
import collections
import json
import resource
import policy
counts = []
losses = []
search = policy._search
def checked_search(*args):
    loss, path, count = search(*args)
    counts.append(count)
    losses.append(loss)
    return loss, path, count
policy._search = checked_search


colors = [bytes.fromhex(h) for h in ('FF6961','FFD166','40D6A0','64ADFF')]
previous = [bytes.fromhex(h) for h in ('596882','53E4E4','FF9F48')]
bar = [bytes.fromhex(h) for h in ('36445B','68829D','ABC0DB','F1F5FF')]
bg = bytes.fromhex('101827')
patterns = ('111111111','010111010','101010101','111010010')
timings = [[], []]
totals = collections.defaultdict(collections.Counter)
sim_steps = 0

def pixel(x, y):
    return 3 * (21 * y + x)

def read(a, x, y):
    p = pixel(x, y)
    return a[p:p+3]

def write(a, x, y, b):
    p = pixel(x, y)
    a[p:p+3] = b

def decode(a,x,y):
    c = read(a,x,y)
    mask = ''.join('0' if read(a,x+i,y+j) == bg else '1'
                   for j in (-1,0,1) for i in (-1,0,1))
    return colors.index(c),patterns.index(mask)

def paste(a,x,y,bx,by):
    for j in (-1,0,1):
        for i in (-1,0,1):
            write(a,x+i,y+j,read(a,bx+i,by+j) if bx else bg)

def replay(rgb):
    global sim_steps
    a = bytearray(rgb)
    raw = 0
    how = 0
    expected = []
    policy._plan.clear()
    for t in range(16):
        obs = bytes(a)
        begin = time.perf_counter_ns()
        sim_steps += 1
        act,msg = policy.decide(obs)
        timings[int(t>0)].append((time.perf_counter_ns() - begin)/1000000)
        assert type(act) is int and act in range(4)
        assert len(json.dumps([act,msg])) < 8192
        x = 2 + 5*act
        c,s = decode(a,2,2)
        d,g = decode(a,x,7)
        kind = 0
        if c==d and s!=g:
            kind = 1
        if c!=d and s==g:
            kind = 2
        expected.append(raw+int(msg.split('最高')[1].split('原始')[0]))
        gain = (4+2*(kind!=how)) if kind else 0
        assert '本步得'+str(gain)+'分' in msg
        raw += gain
        how = kind
        paste(a,2,2,x,7)
        for y in (7,12,17):
            paste(a,x,y,x,y+5)
        paste(a,x,22,None,None)
        for j in (1,2,3):
            for i in (16,17,18):
                write(a,i,j,previous[how])
        write(a,t+2,26,bar[3])
        for i in range(16):
            write(a,i+2,28,bar[max(0,min(3,raw//2-3*i))])
    assert all(v==raw for v in expected)
    assert not policy._plan
    assert (96-raw)//2 == losses[-1]
    return raw*100//96

try:
    for game in json.load(open('feedback0.json'))['games']:
        score = replay(base64.b64decode(game['frames'][0][0]))
        s = totals[game['variant']]
        s['局数'] += 1
        s['胜局'] += score>=75
        s['总分'] += score
        s['退步'] += score<game['score']
        s["超越"] += score > game["score"]
    print(dict(totals))
    print("达标",sum(x<=12 for x in losses),"未达标最小损失",min(x for x in losses if x>12),"平均扩展数和最大扩展数",sum(counts)/len(counts),max(counts))
    for name,lat in zip(('首步','后续'),timings):
        print(name,'P95、最大耗时（毫秒）',sorted(lat)[len(lat)*95//100-1],max(lat))
finally:
    print('模拟步数',sim_steps,'峰值KiB',resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'CPU',time.process_time()-start_cpu)
