extends StaticBody2D
## Shrine / cave mouth: solid stonework with a Warp in its doorway.

@export_file("*.tscn") var target_area: String
@export var target_spawn: StringName = &"start"


func _ready() -> void:
	collision_layer = 1
	var w := $Warp as Warp
	w.target_area = target_area
	w.target_spawn = target_spawn
