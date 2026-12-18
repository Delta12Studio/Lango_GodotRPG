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
	var l := Label.new()
	l.text = str(amount) + (" " + tag if tag != "" else "")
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
	l.global_position = foe.global_position + Vector2(-20 + randf_range(-5.0, 5.0), -42)
	var tw := l.create_tween()
	tw.tween_property(l, "position:y", l.position.y - 12.0, 0.55).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(l, "modulate:a", 0.0, 0.25).set_delay(0.4)
	tw.tween_callback(l.queue_free)
