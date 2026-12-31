"""Additional verification of the specific finite-state claims made by B and C."""
from itertools import product


def consistent(rows, update, target=None):
    # Precompute the (bit, slot) indices solely from readings and update table.
    # During search, only branch on still unspecified insertion positions.
    constraints = []
    for t,y in rows:
        bit = 0
        for j,(tool,d) in enumerate(zip(t,y,strict=True)):
            p = int(d)
            k = bit*5+p
            constraints.append((tool,p,k,j==0))
            bit = update[k]
    moves = list(target) if target is not None else [None]*10

    def visit(start,order):
        for i in range(start,len(constraints)):
            tool,p,k,reset = constraints[i]
            if reset:
                order = "01234"
            if order[p]!=tool:
                return
            rest = order[:p]+order[p+1:]
            dest = moves[k]
            if dest is None:
                for j in range(p+1):
                    moves[k] = j
                    yield from visit(i+1,rest[:j]+tool+rest[j:])
                moves[k] = None
                return
            order = rest[:dest]+tool+rest[dest:]
        # An unobserved table entry may still take any permitted value.
        for m in product(*(range(i%5+1) if x is None else (x,) for i,x in enumerate(moves))):
            yield "".join(map(str,m))
    yield from visit(0,"01234")


def solutions(rows,role):
    preset = None if role=="B" else tuple(map(int,"0000000011"))
    return [("".join(map(str,u)),m) for u in product((0,1),repeat=10)
            for m in consistent(rows,u,preset)]
