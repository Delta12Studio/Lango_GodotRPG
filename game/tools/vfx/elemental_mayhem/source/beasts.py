"""Arena material pass for the original beast poses. Run python beasts.py in source/."""
from pathlib import Path
import json
import re
from PIL import Image, ImageDraw

GAME = Path(__file__).resolve().parents[4]
ROOT = GAME / "assets/rebirth"
OUT = ROOT / "beasts"
OUT.mkdir(exist_ok=True)
INK = "#180f29"
GOLD = "#ffba4d"
LIGHT = "#fff4ba"


def corners(im):
    """Trace diagonals on the double density grid before laying in highlights."""
    w,h=im.size
    result=im.resize((2*w,2*h),Image.Resampling.NEAREST)
    src=im.load()
    dest=result.load()
    for x in range(1,w-1):
        for y in range(1,h-1):
            for dx,dy in ((-1,-1),(1,-1),(-1,1),(1,1)):
                side=src[x+dx,y]
                if side==src[x,y+dy] and side!=src[x-dx,y] and side!=src[x,y-dy]:
                    dest[2*x+(dx>0),2*y+(dy>0)]=side
    return result


def jewel(d,x,y,tones,size):
    for c,r in zip(tones,range(size,0,-1)):
        d.polygon([(x,y-r),(x+r,y),(x,y+r),(x-r,y)],fill=c)
    d.point((x-1,y-1),LIGHT)


def slime(im):
    d=ImageDraw.Draw(im)
    x,y,r,b=im.getbbox()
    # Gel rim, reflected skylight, tiny bubbles suspended under the surface.
    for j in range(y+7,b-8):
        line=[u for u in range(x,r) if im.getpixel((u,j))[3]]
        if len(line)>16:
            d.point((line[-1]-3,j),"#aff270" if j<b-14 else "#54ca70")
    for dx,dy,s in [(8,15,2),(12,11,1),(30,8,2),(34,12,1),(15,29,1)]:
        u=x+dx
        v=y+dy
        if im.getpixel((u,v))[1]<110:
            continue
        d.ellipse((u-s,v-s,u+s,v+s),outline="#e4ffb2")
        d.point((u-1,v-1),"#ffffed")
    u=x+17
    v=y+6
    d.line((u-3,v,u+3,v),"#ffffed")
    d.line((u,v-3,u,v+3),"#ffffed")


def wolf(im,side):
    # Register a moonstone clasp to the centre of the blue ruff in every pose.
    d=ImageDraw.Draw(im)
    points=[]
    for y in range(im.height):
        for x in range(im.width):
            r,g,b,a=im.getpixel((x,y))
            if a and b-r>49 and b>128 and g>85:
                points.append((x,y))
    if len(points)<55:
        return
    u=round(sum(x for x,y in points)/len(points))
    v=round(sum(y for x,y in points)/len(points))
    for k in (-9,-4,2):
        x=u-4*side
        y=v+k
        if 0<x<im.width and 0<y<im.height and im.getpixel((x,y))[3]:
            d.line([(x,y),(x-5*side,y+3),(x-9*side,y+3)],"#a5eaff",1)
            d.line([(x-2*side,y+2),(x-6*side,y+4)],"#4484c2",1)
    d.line((u-6,v+5,u+6,v+5),INK,3)
    d.line((u-6,v+4,u+6,v+4),GOLD)
    jewel(d,u,v+5,[INK,"#864338",GOLD,INK,"#289de6","#98faff"],6)


def boar(im,side,front):
    # Brass lamellar shoulder guard, layered leather tabs and enamel studs.
    d=ImageDraw.Draw(im)
    x,y,r,b=im.getbbox()
    u=(x+r)//2 if front else (x+r)//2+side*2
    v=y+round((b-y)*.34)
    for k in (2,1,0):
        width=9-k
        cy=v+k*5
        for pad,c in ((0,INK),(1,"#863f2f"),(2,"#ce722e")):
            w=width-pad
            d.polygon([(u-w,cy-5+pad),(u,cy-8+pad),(u+w,cy-5+pad),
                       (u+w,cy-pad),(u,cy+4-pad),(u-w,cy-pad)],fill=c)
        d.line([(u-width+2,cy-4),(u,cy-6),(u+width-2,cy-4)],GOLD)
        d.point((u-width+3,cy-2),LIGHT)
    jewel(d,u,v-2,[INK,GOLD,"#a73b14","#ff7351"],4)


def practice_post():
    im=Image.open(ROOT/"courtyard/post.png").convert("RGBA")
    d=ImageDraw.Draw(im)
    for r,c in [(14,INK),(13,"#8c4835"),(12,GOLD),(11,"#773431"),(10,"#ea5141"),
                (8,"#ffc774"),(6,"#97273a"),(5,"#ed392c"),(3,INK)]:
        d.ellipse((32-r,43-r,32+r,43+r),c)
    jewel(d,32,43,[INK,GOLD,LIGHT],3)
    for x,y in ((32,31),(32,55),(20,43),(44,43)):
        d.point((x,y),LIGHT)
    im.save(ROOT/"arena_post.png")


def build(name):
    lib=GAME/"assets/characters/enemies"/name/(name+"_frames.tres")
    paths=re.findall(r'path="res://([^"]+.png)"',lib.read_text())
    cell=176 if name!="slime" else 64
    atlas=Image.new("RGBA",(cell*8,cell*((len(paths)+7)//8)))
    slots={}
    for i,path in enumerate(paths):
        im=corners(Image.open(GAME/path).convert("RGBA"))
        side=-1 if "west" in path else 1
        if name=="slime":
            slime(im)
        elif name=="wolf":
            wolf(im,side)
        else:
            boar(im,side,"east" not in path and "west" not in path)
        x=i%8*cell
        y=i//8*cell
        atlas.alpha_composite(im,(x,y))
        slots["res://"+path]=[x,y,*im.size]
    atlas=atlas.quantize(colors=112,method=Image.Quantize.FASTOCTREE).convert("RGBA")
    atlas.save(OUT/(name+".png"))
    (OUT/(name+".json")).write_text(json.dumps(slots,indent=2)+"\n")


for beast in ("wolf","boar","slime"):
    build(beast)
practice_post()
