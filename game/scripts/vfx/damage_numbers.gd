class_name DamageNumbers
extends RefCounted
## Small damage numbers over a foe's head, coloured by the element that dealt them
## (training ground only; toggled on the pause menu's Arena page).
static var enabled := false
const WHITE := Color("#f4f1e8")
const OUTLINE := Color("#0d0c20")
static var _font: Font


static func show(foe: Node2D, amount: int) -> void:
	if amount <= 0 or not is_instance_valid(foe) or not foe.is_inside_tree():
		return
	var color := WHITE
	var tag := ""
	var status := foe.get_node_or_null(^"ElementStatus")
	if status:
		if status.last_element >= 0:
			color = ElementSpells.COLORS[status.last_element]
		tag = status.number_tag
		status.last_element = -1
		status.number_tag = ""
	var visible_numbers := foe.get_tree().get_node_count_in_group(&"mayhem_number")
	if visible_numbers >= 24:
		return
	var l := Label.new()
	l.add_to_group(&"mayhem_number")
	l.add_to_group(&"mayhem_effect")
	l.text = str(amount) + (" " + tag if tag != "" and visible_numbers < 6 else "")
	if _font == null and ResourceLoader.exists("res://assets/fonts/KianaClean12.ttf"):
		_font = load("res://assets/fonts/KianaClean12.ttf")
	if _font:
		l.add_theme_font_override(&"font", _font)
	l.add_theme_font_size_override(&"font_size", 12)
	l.add_theme_color_override(&"font_color", color)
	l.add_theme_color_override(&"font_outline_color", OUTLINE)
	l.add_theme_constant_override(&"outline_size", 3)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.size = Vector2(40, 14)
	l.z_index = 80
	l.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var parent := foe.get_parent()
	parent.add_child(l)
	# Hits that land together (shard fans, Glacier) stack upward instead of on top of each other.
	var now := Time.get_ticks_msec()
	var n := 0
	if now - int(foe.get_meta(&"dn_time", -1000)) < 350:
		n = int(foe.get_meta(&"dn_count", 0)) + 1
	foe.set_meta(&"dn_time", now)
	foe.set_meta(&"dn_count", n)
	var side := 0.0 if n == 0 else (8.0 if n % 2 == 1 else -8.0)
	l.global_position = foe.global_position + Vector2(-20 + side + randf_range(-2.0, 2.0), -42 - 9.0 * mini(n, 4))
	var hero := foe.get_tree().get_first_node_in_group(&"player") as Node2D
	if hero and absf(hero.global_position.x - l.global_position.x - 20) < 33 and absf(hero.global_position.y - l.global_position.y - 20) < 30:
		l.global_position.y = hero.global_position.y - 54
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 12.0, 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.25).set_delay(0.4)
	tw.tween_callback(l.queue_free)
