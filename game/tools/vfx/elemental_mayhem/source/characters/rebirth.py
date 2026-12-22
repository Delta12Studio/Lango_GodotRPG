"""Elemental Mayhem builder extension for the arena protagonist.

From source/ run python characters/rebirth.py. Pass --sample <approved turnaround>
to re-register the source pixels. The checked-in 128px masters are sufficient.
Pillow-only counterpart of puppet.Part for registrations, limbs and cutouts.
"""
import math
import json
from io import BytesIO
from pathlib import Path
import re
import sys
from PIL import Image, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
GAME = HERE.parents[4]
OUT = GAME / "assets/rebirth/hero"
OUT.mkdir(parents=True, exist_ok=True)
MASTER = HERE / "rebirth_base.png"
DIRS = "E SE S SW W NW N NE".split()
DARK = (19, 12, 31)
SIZE = 128


def blank():
    return Image.new("RGBA", (SIZE, SIZE))


def sample(path):
    ref = Image.open(path).convert("RGB")
    assert ref.size == (1774, 887)
    sheet = Image.new("RGBA", (1024, 128))
    for d, j in enumerate((6, 7, 0, 1, 2, 3, 4, 5)):
        x = [246, 663, 1094, 1503, 224, 643, 1112, 1539][j]
        y = 394 if j < 4 else 839
        img = ref.crop((x - 256, y - 432, x + 256, y + 80))
        img.putalpha(Image.new("L", img.size))
        px = img.load()
        for v in range(432 - 384, 433):
            for u in range(59, 452):
                r, g, b, _ = px[u, v]
                if (r-100)**2+(g-134)**2+(b-151)**2 > 42**2:
                    px[u, v] = r, g, b, 255
        sprite = img.resize((128,128), Image.Resampling.BOX)
        sprite.putalpha(sprite.getchannel("A").point(lambda x: 255 if x >= 126 else 0))
        sheet.alpha_composite(sprite, (d*128,0))
    sheet = sheet.quantize(colors=78, method=Image.Quantize.FASTOCTREE).convert("RGBA")
    sheet.save(MASTER)


if "--sample" in sys.argv:
    sample(sys.argv[sys.argv.index("--sample") + 1])
base = Image.open(MASTER).convert("RGBA")
sprites = [base.crop((x, 0, x+128, 128)) for x in range(0, 1024, 128)]


def offset(image, x, y):
    result = blank()
    result.alpha_composite(image, (round(x),round(y)))
    return result


sprites = [offset(s, x, 0) for s,x in zip(sprites, [-4,-6,0,-4,4,-4,-5,-11])]


def motion(img, dx, dy):
    # Chest and neck share lift. Keep both heels planted through the shift.
    result = blank()
    for y in range(128):
        f = min(1, max(0, (94-y)/36))
        row = round(y + dy*f)
        result.paste(img.crop((0, row, 128, row+1)), (round(dx*f),y))
    return result


def cloth(img, i, amplitude):
    # Animate the two free scarf ends independently from the ponytail.
    result = img.copy()
    side = 1 if i in (4,5) else -1
    for x in range(128):
        distance = (x-64)*side
        if distance <= 15:
            continue
        dy = round(amplitude*min(1,(distance-15)/18))
        result.paste(img.crop((x,8,x+1,75)),(x,8+dy))
    return result


def idle(i, frame):
    image = motion(sprites[i],0,[0,1,2,1][frame])
    return cloth(image,i,[0,1,0,-1][frame])


def sheet(action, count, draw):
    atlas=Image.new("RGBA",(128*count,1024))
    for i in range(8):
        for frame in range(count):
            img=draw(i,frame)
            x,y,r,b=img.getbbox()
            assert min(x,y)>0 and max(r,b)<128, (action,i,frame,img.getbbox())
            atlas.alpha_composite(img,(128*frame,128*i))
    dest=OUT/(action+".png")
    buffer=BytesIO()
    atlas.save(buffer,format="PNG")
    if not dest.exists() or dest.read_bytes()!=buffer.getvalue():
        dest.write_bytes(buffer.getvalue())


sheet("idle",4,idle)


# Hand-registered shoulder, elbow and glove routes on the eight masters.
# Each row describes screen left and right limbs. The far arm of a profile
# is fully hidden at rest. The corresponding arm is painted behind the body.
ARMS = [
    [(61,55,61,65,62,75),None],
    [(56,54,52,66,48,75),(71,54,74,67,77,75)],
    [(56,55,53,66,48,76),(72,55,75,67,79,76)],
    [(55,54,52,67,48,76),(71,56,74,68,76,76)],
    [None,(67,56,66,66,65,75)],
    [(58,55,55,66,52,76),(72,56,75,68,76,76)],
    [(56,55,54,67,49,76),(73,55,75,66,79,76)],
    [(57,56,55,67,51,75),(71,55,74,67,77,76)],
]
COVER = ((0,), (0,), (0,1), (0,), (1,), (0,), (0,1), (1,))
COS = [round(math.cos(i*math.pi/4),4) for i in range(8)]
SIN = [round(math.sin(i*math.pi/4),4) for i in range(8)]


def torso(i):
    image = sprites[i].copy()
    draw = ImageDraw.Draw(image)
    for k, arm in enumerate(ARMS[i]):
        if not arm:
            continue
        x,y,u,v,r,s=arm
        # The silhouette behind the glove is either open or part of the coat.
        if i in (0,4):
            draw.rounded_rectangle((x-2,y+2,x+3,s+2),2,fill=(48,37,77))
            draw.line((x-2,64,x+3,64),fill=(234,166,63),width=2)
            draw.line((x-2,78,x+3,68),fill=(70,58,108),width=2)
        else:
            edge = -1 if k==0 else 1
            inset = 3 if k in COVER[i] else 1
            draw.polygon([(x-2*edge, y+4),(x+6*edge,y+3),
                          (r+5*edge,s+3),(r-3*edge,s+3),
                          (u-inset*edge,v)],fill=(0,0,0,0))
    return image


BODY = [torso(i) for i in range(8)]
INK = (20,13,35)
GOLD = (246,173,68)
BRONZE = (160,80,40)
LEATHER = (66,43,51)
HIDE = (109,64,48)
SKIN = (247,165,99)
LIT = (255,208,142)
INDIGO = (51,43,81)


def arm_layer(shoulder, hand, side, open_hand=False):
    x,y=shoulder
    a,b=hand
    # Elbow bends out for a guard and down for a cast. The arm shortens
    # toward camera, preserving the glove size through foreshortening.
    bend = max(0, 1-math.dist(shoulder, hand)/26)
    u=round((x+a)/2+side*7*bend)
    v=round((y+b)/2+6*bend)
    upper=(x,y,u,v)
    lower=(u,v,a,b)
    image=blank()
    draw=ImageDraw.Draw(image)
    def disk(x,y,r,c):
        draw.ellipse((x-r,y-r,x+r,y+r),fill=c)
    for route,width in ((upper,9),(lower,8)):
        draw.line(route,INK,width)
    for px,py,r in ((x,y,5),(u,v,4),(a,b,4)):
        disk(px,py,r,INK)
    draw.line(upper,SKIN,6)
    draw.line((x-1,y,u-1,v),LIT,2)
    disk(x,y,4,INDIGO)
    disk(x-1,y-2,2,(80,69,126))
    draw.line((x-3,y+3,x+3,y+3),GOLD,1)
    draw.line((x-2,y-2,x+1,y-2),(101,85,142),1)
    draw.line(lower,LEATHER,6)
    draw.line((u-1,v,a-1,b),HIDE,2)
    disk(u,v,3,LEATHER)
    disk(u-1,v-1,2,HIDE)
    draw.line((u-2,v,u+2,v),BRONZE,2)
    draw.line((u-2,v,u+1,v),GOLD,1)
    disk(a,b,3,LEATHER)
    draw.line((a-2,b-2,a+2,b-2),GOLD,1)
    disk(a,b,2,SKIN)
    draw.line((a-1,b-1,a+1,b-1),LIT)
    if open_hand:
        for j in [-2,0,2]:
            draw.line((a+j,b,a+j+j//2,b-5),INK,2)
            draw.line((a+j,b,a+j+j//2,b-4),SKIN)
    return image


def legs(i, image, phase, speed):
    if not speed:
        return image
    result=image.copy()
    result.paste((0,0,0,0),(0,92,128,128))
    # Split the boots at the knee, stride on the facing axis. The near
    # boot takes the foreground. Profile poses have one occluded foot.
    for sign in ((1,-1) if i in (0,1,7) else (-1,1)):
        lo,hi=(0,128) if i in (0,4) else ((0,64) if sign<0 else (64,128))
        swing=math.sin(phase)*sign
        lift=round(max(0,math.cos(phase)*sign)*speed*7)
        dx=round((COS[i]*12+SIN[i]*2)*speed*swing)
        dy=round(SIN[i]*4*swing-lift)
        boot=image.crop((lo,89,hi,110))
        if i in (0,4) and sign==1:
            dark=Image.new("RGBA",boot.size,(16,9,38,100))
            boot=Image.blend(boot,dark,0.28)
            boot.putalpha(image.crop((lo,89,hi,110)).getchannel("A"))
        for j in range(89,109+dy):
            t=(j-89)/(20+dy)
            y=round(t*19)
            result.alpha_composite(boot.crop((0,y,hi-lo,y+1)),(lo+round(dx*t),j))
    return result


def rig(i, phase=0, speed=0, lean=0, lift=0, wave=0, hands=None, opened=False):
    dx=round(COS[i]*lean)
    dy=round(lift)
    torso=motion(legs(i,BODY[i],phase,speed),dx,dy)
    torso=cloth(torso,i,wave)
    front=blank()
    back=blank()
    for k in range(2):
        route=ARMS[i][k]
        sign=2*k-1
        explicit=hands and k in hands
        if not route and not explicit and not speed:
            continue
        x,y,_,_,a,b=route or (64,55,64,65,64,75)
        swing=math.sin(phase)*sign
        if explicit:
            a,b=hands[k]
        else:
            a+=round(dx-COS[i]*swing*speed*9+sign*speed)
            b-=round(dy+speed*(abs(swing)*4+3+2*(swing+1)))
        arm=arm_layer((x+dx,y-dy),(a,b),sign,opened and explicit)
        layer=front if k in COVER[i] or (explicit and SIN[i]>0) else back
        layer.alpha_composite(arm)
    back.alpha_composite(torso)
    back.alpha_composite(front)
    return back


def locomotion(i,f,speed):
    t=f*math.pi/4
    return rig(i,t,speed,5*speed,round(3*abs(math.cos(t))*speed),round(4*math.cos(t)))


sheet("walk",8,lambda i,f:locomotion(i,f,0.82))
sheet("run",8,lambda i,f:locomotion(i,f,1.35))
sheet("dash",4,lambda i,f:rig(i,f*1.5,1.38,[3,10,9,5][f],[-2,-6,-5,-2][f],[0,-5,-2,3][f]))
sheet("stop",4,lambda i,f:rig(i,0.65,1-f/3,[-5,-4,-1,0][f],[-3,-2,0,0][f],f-2))


# Derive sockets from the actual directional tracks, measured relative to feet.
CATALOG = GAME / "assets/vfx/mayhem/directional"
BOW = json.loads((CATALOG / "FFF_bow.json").read_text())
SWORD = json.loads((CATALOG / "FFF_sword.json").read_text())
TRACKS = {name:[tuple(map(float,v.split(","))) for v in re.findall(r"Vector4\(([^)]+)\)",body)]
          for name,body in re.findall(r'&"([^"]+)": \[([^\]]+)\]',(GAME/"scripts/player/sword_anchors.gd").read_text())}
sockets={}


def relative(point, origin=(0,0)):
    return (round(64+2*(point[0]-origin[0])),round(108+2*(point[1]-origin[1])))


def grip(name,i,f):
    direction=DIRS[i]
    if i not in (0,4):
        south=i<4
        direction="S" if south else "N"
        x=TRACKS[name+"_"+direction][f][0]
        if (south if name=="magic_spin" else (x<0)!=south):
            direction="SW" if south else "NE"
    return relative(TRACKS[name+"_"+direction][f])


def right(i):
    return int(i>=4)


def reach(i,point,lean,lift,arm):
    x,y,*_=ARMS[i][arm] or (64,55)
    u=x+round(lean*COS[i])
    v=y-round(lift)
    length=math.dist(point,(u,v))
    r=min(1,27/max(length,1))
    return round(u+(point[0]-u)*r),round(v+(point[1]-v)*r)


def weapon(name,n):
    sockets[name]=[[] for i in range(8)]
    def draw(i,f):
        t=f/(n-1)
        p=math.sin(t*math.pi)
        stride=f*math.pi/4
        wave=round(4*math.sin(math.tau*t))
        lean=0
        lift=0
        speed=0
        d=i
        arm=right(d)
        other=None
        if name in ("charge","charge_walk"):
            pos=grip("magic_spin",i,0)
            speed=0.76 if name=="charge_walk" else 0
            lift=round(2*math.cos(stride))
        elif name=="imbue_sword":
            data=SWORD[DIRS[i]+"/infuse"]
            pos=relative(data["anchors_per_frame"]["sword_grip"][f*2],data["anchors"]["caster_feet"])
            if i in (1,2,5,6):
                pos=(128-pos[0],pos[1])
            other=(round(64+(-1 if arm else 1)*(16-9*p)),round(72-19*p))
            lift=round(2*p)
        elif name.startswith("magic_slash") or name in ("attack","spin","magic_spin"):
            spin=name in ("spin","magic_spin")
            source="magic_spin" if spin else "magic_slash_1" if name=="attack" else name
            index=round(t*21) if name=="spin" else round(t*13) if name=="attack" else f
            pos=grip(source,i,index)
            if spin:
                d=(i+round(8*max(0,min(1,(t-.09)/.81))))%8
                arm=right(d)
            lean=round(8*p-3*math.sin(2*t*math.pi))
            lift=round(-4*p)
            speed=.42*p
            stride=math.pi/2
            other=(round(64+(-1 if arm else 1)*(15+8*p)),round(74-14*p))
        elif name in ("magic_bow","imbue_bow","bow"):
            arm=1-right(i)
            data=BOW[DIRS[i]+"/charge"]["anchors"]
            pos=relative(data["bow_hand"], data["caster_feet"])
            idx=([1,1,2,2,2,1][f] if name=="imbue_bow" else round(t*3))
            draw=[.05,.5,1,.21][idx]
            lean=round(5*draw)
            other=(round(64-COS[i]*12*draw+(1 if arm==0 else -1)*5),round(62-draw*13+SIN[i]*4))
        elif name.startswith("shield") or name=="parry":
            arm=1-right(i)
            travel={"shield":t,"shield_lower":1-t,"parry":1+.4*p,"shield_hit":1-.32*p}.get(name,1)
            lean=round((travel-1)*7)
            pos=(round(64+18*COS[i]*travel),round(62+16*(1-travel)+11*SIN[i]*travel))
            if name=="shield_walk":
                speed=.72
        else:
            raise ValueError(name)
        hand=reach(d,pos,lean,lift,arm)
        sockets[name][i].append(hand)
        hands={arm:hand}
        if other:
            hands[1-arm]=other
        return rig(d,stride,speed,lean,lift,wave,hands)
    sheet(name,n,draw)


for name,n in dict(charge=4,charge_walk=8,imbue_sword=8,magic_slash_1=14,
                   magic_slash_2=14,magic_slash_3=18,magic_spin=22,
                   magic_bow=4,imbue_bow=6,shield=4,shield_walk=8,
                   shield_hit=4,parry=4,shield_lower=4,attack=6,spin=8,bow=6).items():
    weapon(name,n)



def gesture(name,n):
    def draw(i,f):
        t=f/(n-1)
        p=math.sin(t*math.pi)
        sign=1 if right(i) else -1
        dx=COS[i]
        dy=SIN[i]
        lift=0
        lean=0
        speed=0
        wave=round(4*math.sin(math.tau*t))
        both=False
        open_hand=True
        crouch=0
        if name in ("death","respawn"):
            descent=t if name=="death" else 1-t
            lean=round(8*descent)
            lift=round(-7*descent)
            speed=descent*.48
            x,y=64+sign*16+dx*lean,74+descent*8
            both=True
            crouch=round(13*descent)
            open_hand=False
        elif name=="item_get":
            x,y=64+sign*(18-4*t),68-round(42*t)
            both=True
            lift=round(3*t)
        elif name=="self_shock":
            x,y=64+sign*(24+5*(f%2)),50+8*(f%2)
            lift=2*(f%2)
            lean=3*(-1)**f
            both=True
        elif name=="hurt":
            lean=[-2,-9,-5,0][f]
            lift=[-1,-4,-1,0][f]
            x,y=64+sign*(14+12*p),74-15*p
            both=True
            speed=p*.7
        elif name=="cast_area":
            rise=[0,.44,.8,1,1,.6,.35,0][f]
            x,y=64+sign*(16+5*rise),73-39*rise
            lift=round(4*rise)
            both=True
        elif name in ("cast_raise","cast_charge","cast_queue"):
            rise=t if name=="cast_raise" else .85+.15*math.sin(t*math.tau)
            x=64+sign*(16+9*rise)
            y=74-rise*32
            lift=round(2*rise)
        elif name in ("cast_forward","cast_hold","hook","push"):
            thrust=[0.6,1,1,.84][f] if name in ("cast_forward","hook") else .83+.11*math.cos(2.4*f)
            x=64+dx*(28*thrust)+sign*10*abs(dy)
            y=54+dy*17*thrust
            lean=round(6*thrust)
            speed=.67 if name=="push" else .1
            both=name=="push"
        else:
            raise ValueError(name)
        hand=reach(i,(x,y),lean,lift,right(i))
        hands={right(i):hand}
        if both:
            other=(128-x+2*dx*lean,y)
            if name=="push":
                other=(x-sign*16*abs(dy),y-6)
            hands[1-right(i)]=reach(i,other,lean,lift,1-right(i))
        image=rig(i,t*math.tau,speed,lean,lift,wave,hands,open_hand)
        if crouch:
            # The boots fold under her knees as the torso drops.
            result=offset(image,0,crouch)
            result.paste((0,0,0,0),(0,108,128,128))
            draw_knee=ImageDraw.Draw(result)
            for x in [54,74] if i not in (0,4) else [64]:
                h=min(6,crouch)
                draw_knee.ellipse((x-7,107-h*2,x+7,107),fill=INK)
                draw_knee.ellipse((x-6,106-h*2,x+6,105),fill=INDIGO)
                draw_knee.line((x-5,106-h,x+1,106-h),BRONZE,2)
                draw_knee.point((x-5,106-h),GOLD)
            return result
        return image
    sheet(name,n,draw)


for name,n in dict(death=6,respawn=6,cast_area=8,cast_charge=4,cast_forward=4,
                   cast_hold=2,cast_queue=4,cast_raise=3,hook=4,hurt=4,
                   item_get=3,push=6,self_shock=8).items():
    gesture(name,n)

(OUT/"sockets.json").write_text(json.dumps(sockets, separators=(",",":"))+"\n")


