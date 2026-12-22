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
        f = min(1, max(0, (89-y)/20))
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
        result.paste((0,0,0,0),(x,8,x+1,73))
        result.paste(img.crop((x,8,x+1,73)),(x,8+dy))
    return result


def idle(i, frame):
    image = sprites[i].copy()
    if frame == 8:
        blink(image,i)
    return cloth(motion(image,0,[0,0,1,1,1,1,0,0,0,0][frame]),i,
                 [-1,0,1,1,0,0,-1,-1,-1,-1][frame])


def blink(img,i):
    eyes = [[(66,36)],[(65,37),(70,36)],[(61,40),(68,39)],[(57,39),(64,39)],
            [(61,38)],[],[],[]]
    d=ImageDraw.Draw(img)
    for x,y in eyes[i]:
        d.rectangle((x-1,y,x+1,y+1),(237,148,94))
        d.line((x-1,y+1,x+1,y+1),DARK)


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


sheet("idle",10,idle)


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
    draw.point((u-2,v),LIT)
    disk(a,b,3,LEATHER)
    draw.line((a-2,b-2,a+2,b-2),BRONZE,1)
    disk(a,b+1,2,HIDE)
    disk(a,b,1,SKIN)
    draw.line((a-1,b-1,a+1,b-1),LIT)
    if open_hand:
        for j in [-2,0,2]:
            draw.line((a+j,b,a+j+j//2,b-5),INK,2)
            draw.line((a+j,b,a+j+j//2,b-4),SKIN)
    return image


def legs(i, image, phase, speed):
    if not speed:
        return image
    # Keep both boots rigid. Move the knee above the ankle, tuck the
    # trailing shin on the return and let the loose pant cuff cover it.
    profile=i in (0,4)
    result=blank()
    for sign in ((1,-1) if i in (0,1,7) else (-1,1)):
        lo,hi=(0,128) if profile else ((0,64) if sign<0 else (64,128))
        foot=image.crop((lo,93,hi,108))
        if profile and sign==(1 if i==0 else -1):
            shade=Image.new("RGBA",foot.size,(16,9,38,100))
            foot=Image.blend(foot,shade,0.28)
            foot.putalpha(image.crop((lo,93,hi,108)).getchannel("A"))
        pivot=63 if profile else 64+sign*10
        swing=math.sin(phase)*sign
        returning=max(0,math.cos(phase)*sign)
        lift=round(returning*speed*6)
        dx=round((COS[i]*(12 if profile else 9)+SIN[i]*1.4)*speed*swing)
        dy=round(SIN[i]*4*speed*swing-lift)
        knee=pivot+round(.8*dx+5*COS[i]*returning),86+round(dy*.45)
        hip=64+(0 if profile else 7*sign),76
        ankle=(pivot+dx,91+dy)
        p=ImageDraw.Draw(result)
        path=[hip,knee,ankle]
        for width,c in ((14,INK),(10,(46,38,66)),(6,(58,48,75))):
            p.line(path,fill=c,width=width,joint="curve")
            u,v=knee
            r=width//2
            p.ellipse((u-r,v-r,u+r,v+r),c)
        p.line((knee[0]-4,knee[1]+1,knee[0],knee[1]-2),(74,62,93),2)
        result.alpha_composite(foot,(lo+dx,93+dy))
    # Keep the gold skirt trim over the articulated thighs.
    coat=image.crop((0,0,128,95))
    mask=ImageDraw.Draw(coat)
    if profile:
        mask.rectangle((55,87,72,94),(0,0,0,0))
    else:
        hem = ([(49,94),(51,84),(60,81),(64,85),(69,82),(76,85),(80,94)] if i<4 else
               [(51,94),(52,87),(62,89),(64,83),(70,89),(76,87),(78,94)])
        mask.polygon(hem,(0,0,0,0))
        mask.rectangle((46,93,83,94),(0,0,0,0))
    result.alpha_composite(coat)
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
            a+=round(dx-COS[i]*swing*speed*9+sign*speed*.6)
            b-=round(dy+speed*(abs(swing)*2+1+2*(swing+1)))
        arm=arm_layer((x+dx,y-dy),(a,b),sign,opened and explicit)
        layer=front if k in COVER[i] or (explicit and SIN[i]>0) else back
        if explicit and i==6:
            # From the rear we still see the elbows either side of the cloak.
            # Draw just the outer portion over the cape. Keep the glove behind.
            edge = (0,0,x,128) if k==0 else (x,0,128,128)
            front.alpha_composite(arm.crop(edge), (edge[0],0))
            layer=back
        layer.alpha_composite(arm)
    back.alpha_composite(torso)
    back.alpha_composite(front)
    return back


def gait(t,speed):
    return t,speed,round(3*speed),round(1.7*math.cos(2*t)*speed),round(3*math.cos(t-.6)*speed)


for action,count,rate in [("walk",12,.92),("run",14,1.22),("sprint",16,1.45)]:
    sheet(action,count,lambda i,f:rig(i,*gait(f*math.tau/count,rate)))


def dodge(f):
    return (f*.63,1.2,[1,3,6,9,10,10,8,6,4,2][f],
            [-1,-3,-5,-6,-5,-4,-3,-2,-1,0][f],round(-4*math.sin(f*.54)))


sheet("dash",10,lambda i,f:rig(i,*dodge(f)))
sheet("start",4,lambda i,f:rig(i,f*.4,(f+1)*.23,1+f,[0,-2,-2,-1][f],-f))
sheet("turn",3,lambda i,f:rig(i,f*.72,.65,[0,-2,2][f],-1,2-f))
sheet("stop",5,lambda i,f:rig(i,.65,1-f/4,[-4,-3,-2,0,0][f],[-2,-1,0,1,0][f],f-2))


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

# Conjured weapons. Coordinates in this section are body-relative, with
# half-height projection for forward reach. Anticipation, contact and the
# recovery are timed to combat ticks by the Arena controller, never by FPS.
WEAPONS = ("fire", "ice", "lightning", "earth", "water")
CLIPS = dict(idle=10, walk=12, run=14, dash=10, charge=8, charge_walk=12,
             strike1=12, strike2=12, strike3=12, release=12, summon=8)
WINDUP = [0, .32, .76, 1, .42, 0, 0, 0, 0, 0, 0, 0]
IMPACT = [0, 0, 0, 0, .63, 1, 1, .82, .56, .28, .10, 0]
FOLLOW = [0, 0, 0, 0, 0, 0, .56, 1, .87, .43, .22, 0]


def armed_pose(element, clip, count, i, f):
    angle=f*math.tau/count
    phase=speed=lean=lift=wave=0
    main=right(i) if element!="water" else 1-right(i)
    x,y=COS[i],SIN[i]
    attack=clip.startswith("strike") or clip=="release"
    wind=WINDUP[f] if attack else 0
    hit=IMPACT[f] if attack else 0
    follow=FOLLOW[f] if attack else 0
    fast=element=="lightning"
    heavy=element in ("fire","earth")
    smash=heavy and clip in ("strike3","release")
    charge=0
    rising=0
    direction=-1 if clip=="strike2" else 1

    if clip in ("walk","run","charge_walk"):
        phase,speed,lean,lift,wave=gait(angle,{"walk":.92,"run":1.22,"charge_walk":.75}[clip])
    elif clip=="idle":
        wave=round(math.sin(angle))
        lift=round(.6+.65*math.sin(angle-.7))
    elif clip=="dash":
        phase,speed,lean,lift,wave=dodge(f)
    elif clip=="summon":
        rising=[0,.18,.65,1,1,.62,.31,0][f]
        wave=round(4*math.sin(angle))
        lift=round(2*rising)
    elif attack:
        phase=math.pi/2
        speed=(.44*wind+.73*hit+.12*follow) * (1.3 if element=="ice" else 1)
        lean=round(-4*wind+hit*(8 if element=="ice" or fast else 5)+2*follow)
        lift=round((3 if smash else -2)*wind-(5 if heavy else 2)*hit-2*follow)
        if clip=="release":
            lean+=round(3*(hit-wind))
            lift+=round(3*wind-2*follow)
        elif clip=="strike2":
            speed*=1.17
            lean+=round(2*(hit+follow))
        elif clip=="strike4":
            lean+=round(4*hit)
            lift+=round(3*wind)
        if element=="water":
            # Reverse weight shift when the string lets go.
            lean=round(3*wind-(6 if clip in ("strike3","release") else 3)*follow)
            lift+=round(direction*2*follow)
        wave=round(4*math.sin(angle-.4))
    if clip in ("charge","charge_walk"):
        charge=[0,.1,.32,.6,.81,.94,1,1][f] if clip=="charge" else 1
        lift-=round(3*charge)
        lean-=round(2*charge)
        wave+=round(3*math.sin(angle))

    def point(depth,lateral,height):
        return (round(64+x*depth-y*lateral),round(63+y*.5*depth+x*.45*lateral+height-lift))

    # Hands share the moving weapon axis. The leading grip extends first.
    if heavy:
        across=direction*(1 if element=="fire" else -1)
        swing=wind-follow
        reach_z=12-9*wind+14*hit-5*follow-7*charge
        side=6*(1-hit)+across*17*swing+11*charge
        up=(4 if element=="earth" else 1)-17*rising-11*charge
        if smash:
            up+=-24*wind+7*follow
            side=side*.4+11*wind
        else:
            up+=(-10 if direction==1 else 6)*swing
        hand=point(reach_z,side,up)

    elif element=="ice":
        thrust=wind+charge
        side=6*(1-hit)
        if clip=="strike3":
            side+=17*(wind-follow)
        reach_z=16-12*thrust+10*hit
        up=-4*thrust-16*rising-4*follow
        hand=point(reach_z,side,up)

    elif fast:
        pair=clip in ("strike3","strike4","release")
        def dagger(which):
            active=pair or which==direction
            d=hit if active else -hit*.48
            wide=16+6*charge+5*wind-8*hit
            if pair and clip=="strike3":
                wide-=16*follow
            h=5-12*rising-7*wind-5*hit+4*follow-8*charge
            return point(5+21*d-9*wind,which*wide,h-which*3)
        hand,other=dagger(1),dagger(-1)
    else:
        draw=max(charge,([0,.33,.74,1,1,0,0,0,0,0,0,0][f] if attack else 0))
        extension=max(draw,hit)
        depth=15+11*extension
        up=4*(1-extension)-14*rising
        if clip=="strike2":
            up+=4*draw
        elif clip in ("strike3","release"):
            up-=5*(draw+follow)
        hand=point(depth,-6*(1-extension),up)
        other=point(depth-6-24*draw,5*(1-extension),up)
    hand=reach(i,hand,lean,lift,main)
    if heavy or element=="ice":
        # Match the back grip to the painted handle. The renderer projects
        # its 32 authored angles onto a slightly foreshortened vertical axis.
        sign=-1 if i in (2,3,4,5) else 1
        if attack:
            facing=i*math.pi/4
            if smash:
                start=-math.pi/2+sign*.35
                h=max(0,min(1,(f-2)/3))
                a=start+((facing-start+math.pi)%math.tau-math.pi)*h*h*(3-2*h)
            elif element=="ice" and clip!="strike3":
                a=facing
            else:
                sweep=[-1,-1.2,-1.35,-1.12,-.6,0,.65,1.12,1.38,1.23,.85,.42]
                a=facing+sign*direction*sweep[f]
        elif element=="ice":
            a=math.atan2(-1.55,sign)
        else:
            a=math.atan2(-.75 if charge or clip=="summon" else .45,sign)
        a=round(a*16/math.pi)*math.pi/16
        distance=16 if element=="ice" else 8
        other=(hand[0]-distance*math.cos(a),hand[1]-distance*math.sin(a)*(1-.19*abs(math.sin(a))))
    other=reach(i,other,lean,lift,1-main)
    image=rig(i,phase,speed,lean,lift,wave,{main:hand,1-main:other})
    if clip=="idle" and f==8:
        # Eye pixels move with the chest in the idle loop.
        blink(image,i)
    return image,hand,other


def armed(element, clip, count):
    name=f"arsenal_{element}_{clip}"
    sockets[name]=[[] for _ in DIRS]
    sockets[name+"_off"]=[[] for _ in DIRS]

    def draw(i,f):
        image,hand,other=armed_pose(element,clip,count,i,f)
        sockets[name][i].append(hand)
        sockets[name+"_off"][i].append(other)
        return image

    sheet(name,count,draw)


for element in WEAPONS:
    for clip,count in CLIPS.items():
        armed(element,clip,count)
armed("lightning","strike4",12)

(OUT/"sockets.json").write_text(json.dumps(sockets, separators=(",",":"))+"\n")
