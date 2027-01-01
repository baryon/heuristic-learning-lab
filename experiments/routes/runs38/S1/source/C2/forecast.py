"""估计第四拍起继续接收预告的增益。在两种信息结构下使用相同的积分网格。"""

# 32 个槽。前五个共用，之后是 25 个两两独立的正交表点，最后两个留空。
# 16 位无符号小格并行计算。1 分用 Q 个单位，最高位留给逐格比较。
Q = 32
N = 32
WORD = 16
DEPTH = 17


def units(n):
    return ((1 << (WORD*n))-1)//65535


ONE = units(N)
SQUARE = units(N*N)
CUBE = units(N*N*N)
G2, G3 = SQUARE << 15, CUBE << 15
COPIES = CUBE // SQUARE
EXPAND = SQUARE // ONE
COMMON = units(5)*65535
NORMAL = (units(25)*65535) << (5*WORD)
SMALL = (1 << WORD)-1


def larger(a,b,guard):
    """高位借位比较，每格选择较大的非负数。"""
    choose = ((a|guard)-b)&guard
    mask = choose - (choose >> 15)
    return b^((a^b)&mask)


@lru_cache(maxsize=32)
def quadrature(h,reverse=False):
    # 模五运算使任意两列都遍历 25 种组合。随余长轮换相机，分散高阶误差。
    rows = [(v,)*4 for v in range(5)]
    for i in range(5):
        for j in range(5):
            y = (i,j,(i+j+h)%5,(i+2*j+2*h)%5)
            if reverse:
                y = tuple(4-t for t in y)
            r = h%4
            rows.append(y[r:]+y[:r])
    rows += [(0,)*4]*2
    return (0,)+tuple(sum((u+1)*Q << (WORD*k) for k,u in enumerate(col)) for col in zip(*rows))


def high_axis(h,n,reverse):
    # v[x] 变为 v[x,y] 或 v[x,y,z]；其余变量在低位。
    repeat = ONE if n == N else SQUARE
    return tuple(sum(((v >> (WORD*i)) & SMALL) << (WORD*i*n) for i in range(N))*repeat
                 for v in quadrature(h,reverse))


@lru_cache(maxsize=4)
def masks(stress,n):
    repeat = CUBE//ONE if n == N*N else EXPAND
    return NORMAL*repeat,COMMON*repeat if stress else 0


def integrate(v,stress,n):
    # 每 32 格一组，按末维求加权和，分母 100。填充槽权重为零。
    # 两档、两方向的完整递推见 verify.py，每格加权和小于 65536。
    normal,shared = masks(stress,n)
    if stress:
        v = (v&normal)*3 + (v&shared)*5
    else:
        v = (v&normal)<<2
    v += v>>16
    v += v>>32
    v += v>>64
    v += v>>128
    v += v>>256
    return memoryview(v.to_bytes(2*N*n+2,'little')).cast('H')[:-1:N].tobytes()


# 四舍五入到最接近 Q 的分数刻度。用 2**26/100 的上取整值，
# 对 [0,65535] 的加权和，最大过量小于 0.01，不会跨下一个整数。
DUPLEX = units(3*N*N)//units(3)


def scale_down(blob):
    spaced = bytearray(6*N*N)
    spaced[::6] = blob[::2]
    spaced[1::6] = blob[1::2]
    value = ((int.from_bytes(spaced,'little') + DUPLEX*50)*671089) >> 26
    keep = memoryview(value.to_bytes(6*N*N,'little')).cast('H')[::3]
    return int.from_bytes(keep.tobytes(),'little')


def pair_values(h,unit,tail,reverse=False):
    """只知道两拍时的最优值，之后接父版尾值。"""
    minimum = min(tail.values())
    future = {s: ((v-minimum)*Q+unit//2)//unit for s,v in tail.items()}
    x = high_axis(h,N,reverse)
    y = quadrature(h-1,reverse)
    part = {}
    for s,actions in NEXT.items():
        best = future[actions[0][1]]*ONE
        for a,t in actions[1:]:
            best = larger(best,y[a]+future[t]*ONE,ONE << 15)
        part[s] = best*EXPAND
    result = {}
    for s,actions in NEXT.items():
        best = part[actions[0][1]]
        for a,t in actions[1:]:
            best = larger(best,x[a]+part[t],G2)
        result[s] = best
    return result


@lru_cache(maxsize=2)
def forecast(stress,reverse=False):
    """当前 X 和下拍 Y 已知，下下拍 Z 尚未揭晓时的期望最优值。
    F(s,X,Y) = E_Z max_a [ X[a] + F'(s_a,Y,Z) ]。
    """
    tail = tails(stress)
    values = [None,None,pair_values(2,*tail[0],reverse)]
    for h in range(3,DEPTH+1):
        previous = values[-1]
        # 各格对已知分数单调。首个格对应已知分数全为 1。
        low = min(q & SMALL for q in previous.values())
        lifted = {s:(v-SQUARE*low)*COPIES for s,v in previous.items()}
        x = high_axis(h,N*N,reverse)
        current = {}
        for s,actions in NEXT.items():
            best = lifted[actions[0][1]]
            for a,t in actions[1:]:
                best = larger(best,x[a]+lifted[t],G3)
            current[s] = scale_down(integrate(best,stress,N*N))
        values.append(current)
    return values


def reduced_scores(state,visible,profiles,stress):
    """以压缩积分点按先第三、再第二、最后第一动作的次序回推。"""
    current,second,third = visible
    cache = {}
    scores = {}
    for a,s1 in NEXT[state]:
        best = None
        for b,s2 in NEXT[s1]:
            f = cache.get(s2)
            if f is None:
                best_c = profiles[NEXT[s2][0][1]]
                for c,s3 in NEXT[s2][1:]:
                    best_c = larger(best_c,profiles[s3]+third[c]*Q*SQUARE,G2)
                f = tuple(memoryview(integrate(best_c,stress,N)).cast('H'))
                cache[s2] = f
            base = second[b]*Q*100
            row = [v+base for v in f]
            best = row if best is None else list(map(max,best,row))
        total = (5*sum(best[:5])+3*sum(best[5:30])) if stress else 4*sum(best[5:30])
        scores[a] = total+current[a]*Q*10000
    return scores


def adjustment(state,visible,remaining,stress):
    # 将独立分支与逐列反向的同一正交表配对，减小高阶联合分布的近似误差。
    h = min(remaining-3,DEPTH)
    delta = {a:0 for a,s1 in NEXT[state]}
    for reverse in (False,True):
        full = forecast(stress,reverse)[h]
        blind = pair_values(h,*tails(stress)[h-2],reverse)
        actual = reduced_scores(state,visible,full,stress)
        limited = reduced_scores(state,visible,blind,stress)
        for a in delta:
            delta[a] += actual[a]-limited[a]
    return delta
