class_name Brazier
extends StaticBody2D
## Stone brazier for torch puzzles. Cold braziers light when hit by Kiana's sword
## (Hitbox on layer "player_attack") or by anything in group "fire" (future fire
## magic / fire arrows). A lit brazier plays the pixelfx "brazier" loop.
## Persistent via `flag` (lit stays lit after leaving the area).

signal lit_changed(lit: bool)

@export var lit: bool = false
@export var light_by_sword: bool = true
@export var forest_offering := false
@export var flag: StringName = &""

@onready var cold: Sprite2D = $Cold
@onready var fire: AnimatedSprite2D = $Fire
@onready var light_area: Area2D = $LightArea


func _ready() -> void:
	collision_layer = 1
	fire.sprite_frames = SheetFrames.get_frames(&"brazier")
	fire.offset = SheetFrames.pivot(&"brazier")
	if flag != &"" and GameState.get_flag(flag):
		lit = true
	light_area.area_entered.connect(_on_area)
	_apply()


func _on_area(a: Area2D) -> void:
	if lit:
		return
	if forest_offering:
		if a.is_in_group(&"fire_breath"):
			light()
			if GameState.get_flag(&"sunleaf_flame_west") and GameState.get_flag(&"sunleaf_flame_east"):
				GameState.award_mana_secret(&"shrine_embers")
		return
	if a.is_in_group(&"fire") or (light_by_sword and a is Hitbox and a.collision_layer & 8 and not a.is_in_group(&"arrow")):
		light()


func light() -> void:
	if lit:
		return
	lit = true
	Audio.sfx(&"brazier_light")
	if flag != &"":
		GameState.set_flag(flag)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"hit-spark", global_position + Vector2(0, -20), 0.0)
	_apply()
	lit_changed.emit(true)


## Switch / puzzle target API (same as doors and chests).
func open(_silent := false) -> void:
	light()


func _apply() -> void:
	cold.visible = not lit
	fire.visible = lit
	if lit:
		fire.play(&"default")
		fire.frame = randi() % maxi(1, fire.sprite_frames.get_frame_count(&"default"))
	else:
		fire.stop()
