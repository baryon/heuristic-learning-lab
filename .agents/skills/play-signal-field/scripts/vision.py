"""Small fixed-format RGB screen for a deterministic local demo. RGB bytes are row-major."""
GAME = 'signal'
FIELD = GAME == 'signal'
W,H = (8,8) if FIELD else (9,17)
CELL = 8
STRIDE = W*CELL*3
SIZE = STRIDE*H*CELL
BG = bytes.fromhex('142337')
PALETTE = [bytes.fromhex(s) for s in ('23344a','58e4bb','fca378','aab2ff','e7cf79','6dc1fa','f082a6','d094ff')]
DIGITS = ['000000000000000','010110010010111','111001111100111','111001111001111','101101111001001',
          '111100111001111','111100111101111','111001001001001','111101111101111']
GLYPH = bytes.fromhex('f5fcff')

def tile(v):
    t=[]
    for y in range(8):
        row=[]
        for x in range(8):
            p=BG
            if x<7 and y<7:
                if FIELD:
                    p=PALETTE[0] if v>=0 else bytes.fromhex('397585')
                    if v>0 and 2<=x<5 and 1<=y<6 and DIGITS[v][3*(y-1)+x-2]=='1':p=GLYPH
                else:p=PALETTE[v]
            row.append(p)
        t.append(b''.join(row))
    return t

TILES={v:tile(v) for v in (range(-1,9) if FIELD else range(8))}
TEMPLATES={b''.join(pixel):v for v,pixel in TILES.items()}

def render(obs):
    grid=obs['grid']
    if not FIELD:
        tray=[[0]*9 for _ in range(4)]
        for x,y in obs['piece']:tray[y][x+3]=obs['color']
        grid=tray+grid
    return b''.join(TILES[v][iy] for row in grid for iy in range(8) for v in row)

def read(pixels):
    if len(pixels)!=SIZE: raise ValueError('unexpected RGB resolution')
    grid=[]
    for j in range(H):
        row=[]
        for i in range(W):
            p=j*STRIDE*8+i*24
            data=b''.join(pixels[s:s+24] for s in range(p,p+STRIDE*8,STRIDE))
            if data not in TEMPLATES:raise ValueError('unknown glyph or theme')
            row.append(TEMPLATES[data])
        grid.append(row)
    if FIELD:return {'grid':grid,'total':8}
    piece=[[x-3,y] for y,row in enumerate(grid[:4]) for x,v in enumerate(row) if v]
    if not piece:raise ValueError('no active piece')
    return {'grid':grid[4:],'piece':piece,'hatch':4}
