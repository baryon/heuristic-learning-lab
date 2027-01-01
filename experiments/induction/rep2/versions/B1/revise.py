s=open("0/policy.py").read()
s=s.replace("def predict(pool):","def predict(pool, diversify, actions, targets):")
s=s.replace("        return count[table], sum(row[z] for row,z in zip(freq, table))","""        main = count[table], sum(row[z] for row,z in zip(freq, table))
        if not diversify:
            return main
        # 出现平票时，优先覆盖已经提交的控制无法照顾的设备
        hits = sum(abs(table[7*x+y]-t) == min(abs(z-t) for z in table[7*x:7*x+7])
                   for x,(t,y) in enumerate(zip(targets,actions)))
        return main, -hits, sum(table)""")
s=s.replace("best_hits","best_score")
s=s.replace("def visit(i, perfect, eligible, hits):","def visit(i, perfect, eligible, hits, one, two, three, four):")
s=s.replace("""        if wins < best_win or (wins == best_win and hits + upper[i] <= best_score):
            return
        if i == 7:
            best_win,best_score = wins,hits
            answer = path.copy()
            return""","""        if wins < best_win:
            return
        # 每张表的 floor(100*k/7) 等于 14*k 加上两个门槛奖励
        if i == 7:
            score = 14*hits + four.bit_count() + perfect.bit_count()
            if wins > best_win or score > best_score:
                best_win,best_score = wins,score
                answer = path.copy()
            return
        if wins == best_win and 14*(hits+upper[i]) + len(pool) + perfect.bit_count() <= best_score:
            return""")
s=s.replace("perfect | (eligible & mask), hits+n)","""perfect | (eligible & mask), hits+n,
                  one | mask, two | (one & mask), three | (two & mask), four | (three & mask))""")
s=s.replace("visit(0,full,full,0)","visit(0,full,full,0,0,0,0,0)")
s=s.replace("    return ([-3 if len(obs)==9 else -1, predict(pool), controls(pool,targets)],why)","""    actions = controls(pool,targets)
    final = len(obs)==9
    diversify = final and rgb[24]==255
    if diversify and len(pool)>1:
        why += '双重平票时优先覆盖控制较差的解，再比较全表亮度。'
    return ([-3 if final else -1, predict(pool,diversify,actions,targets), actions],why)""")
open("1/policy.py","w").write(s)
