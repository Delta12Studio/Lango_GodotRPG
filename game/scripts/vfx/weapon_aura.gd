extends Node2D
## The same elemental marks travel from the ready hand to the shaft.
var hero: Node2D
var bolt: Node2D
var recipe := ""
var time := 0.0


func _ready() -> void:
	z_index = 2


func _physics_process(delta: float) -> void:
	time += delta
	if bolt:
		queue_redraw()
		return
	var current: String = hero.elements.imbue_key
	visible = current != "" and hero.elements.active() and hero.state != hero.State.DEAD
	if not visible:
		return
	recipe = current
	var aim: Vector2 = hero.facing
	var drawn: bool = hero.state == hero.State.BOW
	var reach := 14.0 if drawn else 9.0
	var remaining: float = hero.elements.imbue_left
	var transfer := smoothstep(0.0, 0.23, ElementSpells.IMBUE_TIME[current.length() - 1] - remaining)
	var grip := Vector2(0, -15) + aim * reach + aim.orthogonal() * (0 if drawn else 4)
	global_position = hero.global_position + (aim * 22).lerp(grip, transfer)
	z_index = -1 if aim.y < -0.5 and not drawn else 2
	queue_redraw()


func _draw() -> void:
	if recipe == "":
		return
	for i in recipe.length():
		var c: Color = ElementSpells.COLORS[ElementSpells.LETTERS.find(recipe[i])]
		var t := time * 6 + TAU * i / recipe.length()
		if bolt:
			var width := i - (recipe.length() - 1) * 0.5
			for j in 6:
				var p := Vector2(-4 - 4 * j, width * 2)
				match recipe[i]:
					"I": p.y += (j % 2) * 2
					"L": p.y += 3 * sin(j * 7.7 + floor(time * 21))
					"F": p.y += j * 0.6 * sin(t + j)
					"E": p.y += j * 0.4
					"W": p.y += 2.5 * sin(t + j * 0.8)
				draw_line(p, p + Vector2(4, 0), Color(c, 1.0 - j * 0.15), 2)
		else:
			var p := Vector2(cos(t) * 4, sin(t) * 2).round()
			draw_circle(p, 3.0, Color(c, 0.25))
			draw_circle(p, 1.2, c.lightened(0.25))
