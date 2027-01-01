"""仅计数已有基线上的可选项及得分，不运行新对局。"""
import base64, json, collections, time
t = time.process_time()
data = json.load(open('base.json'))
print(data['by'])
stats = {}
for game in data['games']:
    s = stats.setdefault((game['variant'],game['status']),collections.Counter())
    s['局数'] += 1
    s['累计分'] += game['score']
    counts = collections.Counter()
    for i,(img,act,reason) in enumerate(game['frames']):
        rgb = base64.b64decode(img)
        def px(x,y):
            p=3*(21*y+x)
            return rgb[p:p+3]
        def bd(x,y):
            c=px(x,y)
            return c, tuple(px(x+dx,y+dy)==c for dx in (-1,0,1) for dy in (-1,0,1))
        c,f=bd(2,2)
        p=px(17,2)
        opts=[]
        for j in range(4):
            u,v=bd(2+5*j,7)
            if u==bytes.fromhex('101827'):
                opts.append(-1)
            elif (c==u)==(f==v):
                opts.append(0)
            else:
                opts.append(4 if p==bytes.fromhex('53E4E4' if c==u else 'FF9F48') else 6)
        assert opts[act]==max(opts)
        counts['总步数']+=1
        if opts[act]==0:
            counts['无分步']+=1
        if i<8 and opts.count(opts[act])>=2:
            counts['前八步同分可选']+=1
        if i<8:
            counts['前半原始分']+=opts[act]
        counts['原始分']+=opts[act]
    assert counts['原始分'] * 100//96 == game['score']
    if counts['前八步同分可选']:
        s['前半有同分局']+=1
    s.update(counts)
for key,val in stats.items():
    print(key, val)
print('CPU',time.process_time()-t)
