extends Node2D
## One fixed pixel grid. The exposed plank ends, joints and wear are seeded per home.
var accent := Color("255f78")
var plaster := Color("e9b980")
var grain := RandomNumberGenerator.new()
const INK := Color("281826")
const DARK := Color("502732")
const WOOD := Color("854337")
const LIGHT := Color("c67a48")
const GOLD := Color("f5bd65")

func box(x: int, y: int, w: int, h: int, color: Color) -> void:
	draw_rect(Rect2(x, y, w, h), color)

func _draw() -> void:
	grain.seed = get_parent().name.hash()
	box(-8,-8,496,288,Color("14111f"))
	box(53,22,374,223,Color("0d0b16"))
	box(58,18,364,223,INK)
	# Limewash over a timber frame, with a dado and crown moulding.
	box(68,30,344,60,plaster)
	for i in 200:
		box(grain.randi_range(70,404),grain.randi_range(33,75),grain.randi_range(1,5),1,Color("a24c3429"))
	for i in 8:
		box(68,30+i*3,344,3,Color(0.35,0.12,0.14,(8-i)*0.041))
	box(68,72,344,18,DARK)
	for x in range(68,410,8):
		box(x,74,7,13,WOOD)
		box(x,74,1,13,LIGHT)
	box(68,71,344,2,INK)
	box(68,72,344,1,GOLD)
	box(68,86,344,2,LIGHT)
	for x in [80,154,236,316,392]:
		post(x,30,60)
	# Staggered boards. Dark outlines stay below furniture contrast.
	box(68,90,344,135,Color("733b34"))
	for row in 13:
		var y := 90+row*10
		var x := 68
		while x < 412:
			var width := mini(412-x,grain.randi_range(42,82))
			if 412-x-width < 20: width = 412-x
			var tone := Color("b76c43").lerp(Color("d28b53"),grain.randf())
			box(x+1,y,width-1,9,tone)
			box(x+1,y,width-1,1,tone.lightened(0.14))
			box(x+1,y+8,width-1,1,tone.darkened(0.13))
			for j in 4:
				box(x+grain.randi_range(3,width-15),y+grain.randi_range(2,7),grain.randi_range(2,12),1,Color("85353433"))
			for nail in [x+3,x+width-3]:
				box(nail,y+4,1,1,Color("794034"))
			x += width
	for i in 8:
		var shade := Color(0.18,0.04,0.14,(8-i)*0.055)
		box(68,90+i*2,344,2,shade)
		box(68+i*2,90,2,130,shade)
		box(410-i*2,90,2,130,shade)
		box(68,218-i*2,344,2,shade)
	beam(58,19,364)
	for x in [58,410]:
		post(x,19,212)
		for y in [22,85,157,217]:
			box(x-2,y,16,10,INK)
			box(x-1,y+1,14,7,WOOD)
			box(x-1,y+1,14,2,LIGHT)
			box(x+5,y+4,2,2,GOLD)
	for x in [58,264]:
		beam(x,219,158)
		box(x,231,158,9,DARK)
		box(x+1,232,156,2,WOOD)
	# Woven mat leads into a south-facing threshold.
	box(216,210,48,30,DARK)
	box(218,210,44,28,accent)
	for y in [211,214,231,234]:
		box(218,y,44,1,GOLD)
	for x in range(221,261,4):
		box(x,208,2,2,LIGHT)
		box(x,237,2,2,LIGHT)
	for i in 3:
		box(234+i*2,219+i*2,12-i*4,2,Color("ffe3a0"))
	for x in [207,263]:
		post(x,214,26)

func beam(x: int, y: int, w: int) -> void:
	box(x,y,w,12,INK)
	box(x+1,y+1,w-2,9,WOOD)
	box(x+1,y+1,w-2,2,LIGHT)
	box(x+1,y+8,w-2,2,DARK)
	for i in range(x+6,x+w-24,24):
		box(i,y+grain.randi_range(4,7),grain.randi_range(4,19),1,DARK)
		box(i+2,y+4,1,2,GOLD)

func post(x: int, y: int, h: int) -> void:
	box(x,y,12,h,INK)
	box(x+1,y+1,9,h-2,WOOD)
	box(x+2,y+1,2,h-2,LIGHT)
	box(x+8,y+1,2,h-2,DARK)
	for i in range(y+6,y+h-10,15):
		box(x+6,i,1,8,DARK)
		box(x+5,i+7,1,3,LIGHT)
