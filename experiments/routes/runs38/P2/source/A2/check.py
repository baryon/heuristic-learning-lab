"""用训练反馈首帧重建棋盘，独立执行策略，汇总对比最高分。"""
import time
start=time.process_time()
import base64
import json
import resource
import sys
import policy

expanded = calls = 0
edges=policy._edges
def count_edges(board, reverse):
    global expanded
    expanded += 4
    assert expanded + calls <= 1190000
    return edges(board,reverse)
policy._edges = count_edges

def play(game):
    global calls
    board = bytearray(base64.b64decode(game['frames'][0][0]))
    for j in range(14):
        rgb = bytes(board)
        t = time.perf_counter_ns()
        action, text = policy.decide(rgb)
        (later if j else first).append((time.perf_counter_ns()-t)/1000)
        calls += 1
        assert type(action) == int and 0<=action<=4 and text
        assert len(json.dumps([action,text]).encode())<8192
        if action < 4:
            rows=[action]
            if board[60*action+27] == 255:
                rows.append((action+1)%4)
            for i in rows:
                k=60*i
                board[k:k+30]=board[k+27:k+30]+board[k:k+27]
        k = 240 + (13-j)//7*30 + (13-j)%7*3
        board[k:k+3]=bytes([80,92,112])
    hits=sum(board[k]==255 and board[k+30]==70 for i in range(4)
             for k in range(60*i,60*i+30,3))
    return hits*100//12

games = json.load(open('feedback0.json'))['games']
first,later = [],[]
games.sort(key=lambda g:g["score"])
for variant in ['stress','standard']:
    n=wins=total=diff=0
    for game in games:
        if game["variant"]!=variant:
            continue
        if wins>=4 or expanded+calls>1000000:
            break
        score=play(game)
        n+=1
        wins+=(score>=91)
        total+=score
        diff+=score!=game['score']
    print(variant,n,wins,total,diff)
print("max us, p95 us",[(max(a),sorted(a)[(95*len(a)-1)//100]) for a in [first,later] if a])
print("expansion,row rotations,calls,total",expanded,40*len(first),calls,expanded+40*len(first)+calls)
print("peak kib",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"cpu",time.process_time()-start)
