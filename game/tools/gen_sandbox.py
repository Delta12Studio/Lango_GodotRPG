import json
ext=[]; subs=[]; nodes=[]
def ext_res(t,p):
    for i,(tt,pp) in enumerate(ext):
        if pp==p: return i+1
    ext.append((t,p)); return len(ext)
def sub(kind,props):
    sid=f"s{len(subs)+1}"; subs.append((kind,sid,props)); return sid
def inst(name,scene,pos,parent="Entities",props=None):
    i=ext_res("PackedScene",scene)
    s=f'[node name="{name}" parent="{parent}" instance=ExtResource("{i}")]\nposition = Vector2({pos[0]}, {pos[1]})\n'
    for k,v in (props or {}).items(): s+=f"{k} = {v}\n"
    nodes.append(s)
P="res://scenes/"
area=ext_res("Script","res://scripts/core/area.gd")
ground=ext_res("Texture2D","res://assets/tiles/sandbox_ground.png")
nodes.append(f'[node name="Sandbox" type="Node2D"]\nscript = ExtResource("{area}")\narea_name = "Sunleaf Glade (sandbox)"\n')
nodes.append(f'[node name="Ground" type="Sprite2D" parent="."]\nz_index = -10\ntexture = ExtResource("{ground}")\ncentered = false\n')
# bounds + water + tree wall
bounds=[(480,-8,960,16),(480,280,960,16),(-8,136,16,272),(968,136,16,272),
        (872,72,16,144),(872,220,16,104)]  # tree wall with gap at y 128..176
for c in json.load(open('/tmp/water_cells.json')):
    bounds.append((c[0]*16+8,c[1]*16+8,16,16))
nodes.append('[node name="Bounds" type="StaticBody2D" parent="."]\n')
for i,(x,y,w,h) in enumerate(bounds):
    sid=sub("RectangleShape2D",f"size = Vector2({w}, {h})")
    nodes.append(f'[node name="B{i}" type="CollisionShape2D" parent="Bounds"]\nposition = Vector2({x}, {y})\nshape = SubResource("{sid}")\n')
nodes.append('[node name="Entities" type="Node2D" parent="."]\ny_sort_enabled = true\n')
n=0
def tree(x,y):
    global n; n+=1; inst(f"Tree{n}",P+"props/tree.tscn",(x,y))
for x in range(260,960,44): tree(x,22)
for x in range(16,960,44): tree(x,282)
for y in range(40,120,30): tree(872,y)
for y in range(216,272,30): tree(872,y)
tree(16,60); tree(20,230); tree(430,60)
inst("Sign",P+"props/sign.tscn",(112,124),props={"text":'"Sunleaf Glade. Push the rune block onto the switch to the east!\\n(Move: WASD / arrows   Sword: J or Space, hold for a spin   Dash: K or Shift   Talk: E)"'})
for i,(x,y) in enumerate([(200,200),(222,214),(246,200),(300,86),(324,96),(560,232),(590,240)]):
    inst(f"Bush{i}",P+"props/bush.tscn",(x,y))
inst("Slime1",P+"enemies/slime.tscn",(320,200)); inst("Slime2",P+"enemies/slime.tscn",(380,116))
inst("Bat1",P+"enemies/bat.tscn",(560,70)); inst("Bat2",P+"enemies/bat.tscn",(830,236))
inst("PushBlock",P+"props/push_block.tscn",(656,112))
inst("Switch",P+"props/floor_switch.tscn",(720,176),props={"targets":'Array[NodePath]([NodePath("../Chest")])',"flag":'&"sandbox_switch"'})
inst("Chest",P+"props/chest.tscn",(800,96),props={"hidden_until_revealed":"true","contents":"0"})
inst("LockedDoor",P+"props/locked_door.tscn",(872,160))
inst("HeartContainer",P+"props/heart_container.tscn",(924,150),props={"kind":"2","flag":'&"sandbox_heart"'})
nodes.append('[node name="Spawns" type="Node2D" parent="."]\n')
nodes.append('[node name="start" type="Marker2D" parent="Spawns"]\nposition = Vector2(64, 140)\n')
out=f'[gd_scene load_steps={len(ext)+len(subs)+1} format=3]\n\n'
for i,(t,p) in enumerate(ext): out+=f'[ext_resource type="{t}" path="{p}" id="{i+1}"]\n'
out+="\n"
for k,sid,pr in subs: out+=f'[sub_resource type="{k}" id="{sid}"]\n{pr}\n\n'
out+="\n".join(nodes)
open('/home/user/lango_godotrpg/game/scenes/levels/sandbox.tscn','w').write(out)
print(len(ext),len(subs))
