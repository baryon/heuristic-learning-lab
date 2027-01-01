"""Extract only the public fields in task.json from each RGB frame."""
def decode(rgb):
    def bar(y,x,n):
        i = 69*y+3*x
        return n-rgb[i:i+3*n:3].count(53)
    def tile(y,x):
        i = 69*y+3*x
        return rgb[i:i+3]
    lakes = {tile(3+2*i,0):i for i in range(4)}
    villages = {tile(3+2*i,12):i for i in range(5)}
    return dict(day=rgb[69:105:3].index(244),points=bar(0,13,10)*10+bar(1,13,10),
                water=[bar(y,3,7) for y in range(3,10,2)],
                count=[bar(y,21,2) for y in range(3,12,2)],
                routes=[[lakes[tile(y,x)] for x in (15,18)] for y in range(3,12,2)],
                hot=[villages[tile(0,x)] for x in (0,4,8)],
                orders=[[villages[tile(y,3)],bar(y,6,3),bar(y,10,7)]
                        for y in (13,15,18,20) if tile(y,3) in villages])
