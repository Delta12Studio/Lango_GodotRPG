"""Kiana's element casting frames from the PixelLab Kiana v2 download (STUDIO.md "Kiana animations").

    python3 game/tools/make_cast_frames.py <unzipped character download>/Idle/animations game/assets/characters/kiana/animations

Every clip ends up 68x68 like her other animations, feet on the same row as idle. Clips made from
a custom start frame come back on a wider canvas and are cropped back by matching that start frame
to the charge pose. PixelLab drew its own swirls into the area slam and a cyan glove glow into the
east charge: both are removed, since the real effects come from the caster. Needs numpy, Pillow, scipy.
"""
import glob,os,sys,numpy as np
from PIL import Image
from scipy import ndimage
A=sys.argv[1]; OUT=sys.argv[2]
G=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','assets','characters','kiana')
DIRS=['south','east','north','west']
def load(an,d): return [np.array(Image.open(f).convert('RGBA')) for f in sorted(glob.glob(f'{A}/{an}/{d}/frame_*.png'))]
def charge_src(d): return ('cast_charge_north' if d=='north' else 'cast_charge')
def align(frames,ref):
    a=frames[0]; H,W=a.shape[:2]
    if (H,W)==(68,68): return frames
    best=None
    for dy in range(H-67):
        for dx in range(W-67):
            c=a[dy:dy+68,dx:dx+68]
            s=(c[:,:,3]>0)!=(ref[:,:,3]>0)
            n=s.sum()
            if best is None or n<best[0]: best=(n,dx,dy)
    n,dx,dy=best
    # make sure nothing is lost when cropping
    out=[]
    for f in frames:
        lost=(f[:,:,3]>0).sum()-(f[dy:dy+68,dx:dx+68,3]>0).sum()
        if lost: print('  warn: crop loses',lost,'px')
        out.append(f[dy:dy+68,dx:dx+68].copy())
    print('  aligned',W,H,'->',dx,dy,'mismatch',n)
    return out
def strip_fx(f,base_cols,strokes=False):
    a=f.copy(); m=a[:,:,3]>0
    rgb=a[:,:,:3].astype(int); luma=(rgb*[0.3,0.59,0.11]).sum(2)
    cols=[tuple(x) for x in rgb.reshape(-1,3)]
    novel=np.array([c not in base_cols for c in cols]).reshape(68,68)
    fx=m&(luma>170)&novel
    # pale cool swirls (white to ice blue) drawn as big strokes are effects, not cloth
    pale=m&(luma>140)&(rgb[:,:,2]>=rgb[:,:,0]-5)
    lab,n=ndimage.label(pale,structure=np.ones((3,3)))
    for i in range(1,n+1 if strokes else 1):
        if (lab==i).sum()>=10: fx|=lab==i
    a[fx]=0
    # drop small specks no longer attached to the body
    m=a[:,:,3]>0; lab,n=ndimage.label(m,structure=np.ones((3,3)))
    if n>1:
        sizes=ndimage.sum(m,lab,range(1,n+1)); keep=np.argmax(sizes)+1
        for i in range(1,n+1):
            if i!=keep and sizes[i-1]<12: a[lab==i]=0
    return a
def base_colours(d,acts='*'):
    s=set()
    for f in glob.glob(f'{G}/animations/{acts}/{d}/*.png')+[f'{G}/rotations/{d}.png']:
        a=np.array(Image.open(f).convert('RGBA')); s|=set(map(tuple,a[a[:,:,3]>0][:,:3].tolist()))
    return s
GLOVE=[(119,49,37),(166,53,27),(171,81,36),(236,155,66)]
def unglow_hand(f):
    # the east charge/queue frames paint the raised glove as a cyan glow: give it back its leather
    a=f.copy(); rgb=a[:,:,:3].astype(int)
    m=(a[:,:,3]>0)&(rgb[:,:,2]>200)&(rgb[:,:,2]>rgb[:,:,0]+100)
    m[30:,:]=False; m[:,:38]=False
    l=(rgb*[0.3,0.59,0.11]).sum(2)
    for y,x in zip(*np.nonzero(m)):
        a[y,x,:3]=GLOVE[min(3,max(0,int((l[y,x]-150)/12)))]
    return a
def jitter(f,dx):
    return np.roll(f,dx,axis=1)
def save(an,d,frames):
    p=f'{OUT}/{an}/{d}'; os.makedirs(p,exist_ok=True)
    for f in glob.glob(p+'/*.png'): os.remove(f)
    for i,f in enumerate(frames): Image.fromarray(f).save(f'{p}/frame_{i:03d}.png')
for d in DIRS:
    print(d); base=base_colours(d)
    ch=load(charge_src(d),d); ref=ch[5]
    clean=lambda fr:[unglow_hand(f) for f in fr] if d=='east' else fr
    ch=clean(ch)
    save('cast_raise',d,ch[0:3]); save('cast_charge',d,[ch[3],ch[4],ch[5],ch[4]])
    q=clean(align(load('cast_queue2',d),ref)); save('cast_queue',d,q[1:5])
    # south and north were redrawn so the palm pushes toward and away from the camera, not sideways
    fsrc={'west':'cast_forward_west','south':'cast_forward_south2','north':'cast_forward_north4'}.get(d,'cast_forward2')
    fw=clean(align(load(fsrc,d),ref))
    if d=='north': save('cast_forward',d,[fw[1],fw[2],fw[4],fw[6]]); save('cast_hold',d,[fw[6],fw[8]])
    else: save('cast_forward',d,fw[2:6]); save('cast_hold',d,[fw[5],fw[6]])
    nb=base_colours(d,'idle'); save('cast_area',d,[strip_fx(f,nb,True) for f in load('cast_area',d)])
    save('imbue_sword',d,load('imbue_sword',d))
    save('imbue_bow',d,load('imbue_bow',d))
    s=clean(load('self_shock2',d))
    save('self_shock',d,[s[0],s[1],jitter(s[2],1),jitter(s[2],-1),jitter(s[3],1),jitter(s[3],-1),s[4],s[5]])
