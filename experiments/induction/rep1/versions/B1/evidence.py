import json,time,collections
start=time.process_time()
record=json.load(open('feedback.json'))
for mode in ('stress','standard'):
    games=[(i,g) for i,g in enumerate(record['games']) if g['mode']==mode]
    counts=collections.Counter()
    misses=collections.Counter()
    examples={}
    for i,g in games:
        visible=g['visible']
        decisions=g['decisions']
        n=int(decisions[-1][1].split('有')[1].split('种')[0])
        counts[n]+=1
        for t,(j,z) in enumerate(visible[2:]):
            guess=decisions[t][0][1][j]
            misses[t]+=int(z!=guess)
            if z!=guess and t not in examples:
                examples[t]=(i,visible[:t+2],j,guess,z,decisions[t][1],decisions[t+1][1])
    print(mode,'group sizes',counts,'misses by step',misses)
    print('example last fallible step',examples[max(examples)])
print('cpu',time.process_time()-start)
