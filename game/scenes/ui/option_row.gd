class_name OptionRow
extends Button
## One line of a tool menu: a label, and on the right the current value.
## Up / down moves between rows. Left / right changes the value, A / Enter / click steps it
## forward (or runs the row, when it has no value).

var _read: Callable      ## () -> String; invalid for a plain action
var _change: Callable    ## (step: int) -> void
var _value: Label


## A row that does something: action() -> void.
static func action(text_: String, run: Callable) -> OptionRow:
	var row := OptionRow.new()
	row._setup(text_)
	row.pressed.connect(run)
	return row


## A row with a value: read() -> String, change(step) -> void.
static func option(text_: String, read: Callable, change: Callable) -> OptionRow:
	var row := OptionRow.new()
	row._setup(text_)
	row._read = read
	row._change = change
	row._value = UIStyle.label("", UIStyle.TEAL)
	row._value.set_anchors_preset(Control.PRESET_FULL_RECT)
	row._value.offset_right = -7
	row._value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	row._value.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	row.add_child(row._value)
	row.pressed.connect(func(): row.step(1))
	row.refresh()
	return row


static func toggle(text_: String, read: Callable, write: Callable) -> OptionRow:
	return option(text_, func(): return "On" if read.call() else "Off",
			func(_step): write.call(not read.call()))


## Cycles through `values`, shown as `names`.
static func choice(text_: String, names: Array, values: Array, read: Callable, write: Callable) -> OptionRow:
	var at := func() -> int: return maxi(0, values.find(read.call()))
	return option(text_, func(): return names[at.call()],
			func(step_): write.call(values[wrapi(at.call() + step_, 0, values.size())]))


func _setup(text_: String) -> void:
	text = text_
	alignment = HORIZONTAL_ALIGNMENT_LEFT
	mouse_entered.connect(grab_focus)


func has_value() -> bool:
	return _change.is_valid()


func value_text() -> String:
	return _value.text if _value else ""


func refresh() -> void:
	if _value:
		_value.text = "< %s >" % _read.call()


func step(by: int) -> void:
	_change.call(by)
	refresh()


func _gui_input(event: InputEvent) -> void:
	var by := int(_pressed_now(event, &"ui_right")) - int(_pressed_now(event, &"ui_left"))
	if by == 0:
		return
	accept_event()   # never jumps sideways out of the list
	if has_value():
		step(by)
		Audio.sfx(&"ui_move")


## Held keys repeat. A stick sends an event for every wobble, so it counts once per push.
static func _pressed_now(event: InputEvent, action_: StringName) -> bool:
	if event is InputEventJoypadMotion:
		return Input.is_action_just_pressed_by_event(action_, event)
	return event.is_action_pressed(action_, true)
