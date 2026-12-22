class_name ControlsList
extends RefCounted
## The control bindings as shown to the player: action, keyboard, gamepad.
## Used by the title screen and, in arena mode, by the pause menu.

const ROWS := [
	["Move", "WASD / Arrows", "Left stick / D-pad"],
	["Run (hold)", "Shift", "B"],
	["Sword (hold: spin)", "J / Z", "A"],
	["Dash", "K / X", "B"],
	["Talk / open", "E / Enter / C", "Y"],
	["Shield (hold)", "U / V", "LB / LT"],
	["Use item", "L / Q", "X"],
	["Switch item", "Tab", "RB"],
	["Hold to queue, release to cast", "F / Space", "RT"],
	["Pause", "Esc / P", "Start"],
	["World map", "M", "Back / Select"],
	["Menus: confirm / back", "Enter / Esc", "A / B"],
]


## The same list for the arena: no one to talk to, no map, two shortcuts instead.
static func arena_rows() -> Array:
	var out := []
	for row in ROWS:
		match row[0]:
			"Talk / open", "Use item", "Switch item": pass
			"Sword (hold: spin)": out.append(["Attack / hold to charge", "J / Z", "A"])
			"Shield (hold)":
				out.append(["Conjure / empty to dismiss", "H", "LT"])
				out.append(["Area / twice for self", "U", "LB"])
				out.append(["Fire / Ice / Bolt / Earth / Water", "L O I K J", "B RB Y A X"])
			"World map": out.append(["Arena menu", "M", "Back / Select"])
			"Pause": out.append_array([row, ["Restart encounter", "R", "Pause menu"]])
			_: out.append(row)
	return out


static func fill(parent: Control, rows: Array) -> void:
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 1)
	parent.add_child(grid)
	for row in [["", "Keyboard", "Gamepad"]] + rows:
		for i in 3:
			var l := Label.new()
			l.text = row[i]
			if row[0] == "":
				l.add_theme_color_override("font_color", UIStyle.GOLD)
			elif i == 0:
				l.add_theme_color_override("font_color", UIStyle.MUTED)
			grid.add_child(l)
	parent.add_child(UIStyle.divider())
	var touch := UIStyle.label("Hold F, RT or touch M. Add up to three elements.\nArea U / LB    Imbue H / LT    Clear N / R3    Pause for Combos", UIStyle.MUTED)
	if GameMode.is_arena():
		touch.text = "Hold F, RT or touch M. Queue one element and tap H or LT to conjure. Release to equip. Clear with N or R3."
	touch.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	touch.custom_minimum_size = Vector2(360, 0)
	parent.add_child(touch)
