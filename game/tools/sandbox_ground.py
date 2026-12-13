import json,sys
from PIL import Image
def load(name):
    d=json.load(open(name+'.json')); sheet=Image.open(name+'.png').convert('RGBA'); t={}
    for x in d['tileset_data']['tiles']:
        c=x['corners']; k=tuple(1 if c[q]=='upper' else 0 for q in ('NW','NE','SW','SE'))
        b=x['bounding_box']; t[k]=sheet.crop((b['x'],b['y'],b['x']+16,b['y']+16))
    return t
g=load('grass'); w=load('water')
W,H=60,17
# vertex grid: 1 = grass, 0 = dirt ; water separately: 1 = grass,0 = water
v=[[1]*(W+1) for _ in range(H+1)]
for y in range(H+1):
    for x in range(W+1):
        # winding path through both rooms
        if 7<=y<=10 and x<=58: v[y][x]=0
        if 20<=x<=23 and y>=8: v[y][x]=0
        if 38<=x<=52 and 4<=y<=13: v[y][x]=0   # puzzle courtyard
wv=[[1]*(W+1) for _ in range(H+1)]
for y in range(H+1):
    for x in range(W+1):
        if (x-8)**2/18+(y-3)**2/5<1: wv[y][x]=0
out=Image.new('RGBA',(W*16,H*16))
for y in range(H):
    for x in range(W):
        wk=(wv[y][x],wv[y][x+1],wv[y+1][x],wv[y+1][x+1])
        if wk!=(1,1,1,1): t=w[wk]
        else: t=g[(v[y][x],v[y][x+1],v[y+1][x],v[y+1][x+1])]
        out.alpha_composite(t,(x*16,y*16))
out.save(sys.argv[1])
# water collision cells
cells=[(x,y) for y in range(H) for x in range(W) if sum((wv[y][x],wv[y][x+1],wv[y+1][x],wv[y+1][x+1]))<=1]
json.dump(cells,open(sys.argv[2],'w'))
