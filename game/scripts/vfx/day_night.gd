class_name DayNight
extends CanvasModulate
## Day/night tint for an outdoor level. Add scenes/vfx/day_night.tscn to the level root (one per level;
## Godot allows one CanvasModulate per canvas). Leave it out of dungeons and interiors.
## Fire lights (group "vfx_lights") brighten as it gets dark. Save/load `time_of_day`.

signal hour_changed(hour: int)
signal night_started
signal day_started

## Real seconds for a full 24 h cycle.
@export var day_length_sec := 480.0
## 0..24
@export_range(0.0, 24.0, 0.25) var time_of_day := 8.0
@export var running := true
## Follow the shared world clock (GameState.clock_hour) so time carries between areas.
@export var global_clock := true

## Key colours through the day: hour -> tint.
const KEYS := [
	[0.0, Color(0.30, 0.32, 0.58)],
	[4.5, Color(0.32, 0.34, 0.60)],
	[6.0, Color(0.85, 0.66, 0.72)],
	[7.5, Color(1.0, 0.94, 0.88)],
	[9.0, Color(1, 1, 1)],
	[16.5, Color(1, 1, 1)],
	[18.0, Color(1.0, 0.82, 0.62)],
	[19.5, Color(0.62, 0.50, 0.72)],
	[21.0, Color(0.32, 0.34, 0.60)],
	[24.0, Color(0.30, 0.32, 0.58)],
]

var _last_hour := -1
var _was_night := false


func _ready() -> void:
	add_to_group(&"day_night")
	if global_clock:
		time_of_day = GameState.clock_hour
	_was_night = is_night()
	_apply()


func _process(delta: float) -> void:
	if global_clock:
		if running and not get_tree().paused:
			GameState.set_clock(GameState.clock_hour + delta * 24.0 / day_length_sec)
		time_of_day = GameState.clock_hour
	elif running:
		time_of_day = fposmod(time_of_day + delta * 24.0 / day_length_sec, 24.0)
	_apply()


func is_night() -> bool:
	return time_of_day >= GameState.NIGHT_START or time_of_day < GameState.DAY_START


## 0 in full daylight, 1 at midnight. Used for light energy.
func darkness() -> float:
	var c := tint_at(time_of_day)
	return clampf((1.0 - c.v) / (1.0 - KEYS[0][1].v), 0.0, 1.0)


func tint_at(hour: float) -> Color:
	for i in range(1, KEYS.size()):
		if hour <= KEYS[i][0]:
			var a = KEYS[i - 1]
			var b = KEYS[i]
			return (a[1] as Color).lerp(b[1], (hour - a[0]) / (b[0] - a[0]))
	return KEYS[0][1]


func _apply() -> void:
	color = tint_at(time_of_day)
	var d := darkness()
	for l in get_tree().get_nodes_in_group(&"vfx_lights"):
		l.energy = float(l.get_meta(&"base_energy", 0.9)) * d
	var h := int(time_of_day)
	if h != _last_hour:
		_last_hour = h
		hour_changed.emit(h)
	var n := is_night()
	if n != _was_night:
		_was_night = n
		if n:
			night_started.emit()
		else:
			day_started.emit()
