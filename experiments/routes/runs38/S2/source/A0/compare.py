"""复用 check 的独立样本序列，对照只向后多看一次揭示的方案。"""
import random
import time
import check
import one_unknown as trial


def run(n,seed):
    rng = random.Random(seed)
    delays=[[] for _ in range(20)]
    check.p=trial
    for s in (False,True):
        check.check(rng,s)
        wins = total = 0
        for _ in range(n):
            seq = [(0,) + ((rng.randint(1,5),)*4 if s and rng.randrange(4)==0 else
                           tuple(rng.randint(1,5) for _ in range(4))) for _ in range(20)]
            score = check.play(seq,s,delays)
            total += score
            wins += score>=76
        print('stress',s,'wins',wins,'mean',total/n)
    print('sim_steps',n*40,'CPU',time.process_time())


if __name__ == '__main__':
    run(384,47032)
