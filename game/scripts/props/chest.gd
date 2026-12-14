class_name Chest
extends StaticBody2D
## Treasure chest. Hidden chests appear when reveal() is called (switch target:
## open() is an alias). Interact to open; gives `contents`.

enum Contents { SMALL_KEY, HEART_CONTAINER, NOTHING, ITEM, GLIMMERS }

@export var contents: Contents = Contents.SMALL_KEY
## For contents = ITEM: an id from data/items.json and how many (ammo, bombs).
## For contents = GLIMMERS: item_count is the number of Glimmers.
@export var item_id: StringName = &""
@export var item_count: int = 1
@export var hidden_until_revealed: bool = false
@export var flag: StringName = &""
@export_multiline var message: String = ""

const STARTER_AMMO := 15

var opened := false
@onready var sprite: AnimatedSprite2D = $Sprite
@onready var shape: CollisionShape2D = $Shape


func _ready() -> void:
	if flag == &"":
		flag = StringName("chest_" + str(get_path()).md5_text().left(8))
	if sprite.sprite_frames == null:
		sprite.sprite_frames = SheetFrames.get_frames(&"chest-open")
		sprite.offset = SheetFrames.pivot(&"chest-open")
	sprite.frame = 0
	if GameState.get_flag(flag):
		opened = true
		sprite.frame = sprite.sprite_frames.get_frame_count(&"default") - 1
	elif hidden_until_revealed and not GameState.get_flag(StringName(String(flag) + "_shown")):
		visible = false
		shape.disabled = true


func open(_silent := false) -> void:
	reveal()


func reveal() -> void:
	if visible:
		return
	visible = true
	shape.set_deferred(&"disabled", false)
	GameState.set_flag(StringName(String(flag) + "_shown"))
	Audio.sfx(&"warp")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position, 0.0)


func interact(_by: Node) -> void:
	if opened or not visible:
		return
	opened = true
	GameState.set_flag(flag)
	sprite.play(&"default")
	Audio.sfx(&"chest_open")
	await get_tree().create_timer(0.9).timeout
	sprite.pause()
	match contents:
		Contents.SMALL_KEY:
			GameState.add_key()
			GameState.say(message if message != "" else "You found a small key!")
		Contents.HEART_CONTAINER:
			GameState.add_heart_container()
			GameState.say(message if message != "" else "A Heart Container! Kiana feels stronger.")
		Contents.GLIMMERS:
			Audio.jingle(&"item_fanfare")
			var room := GameState.max_glimmers - GameState.glimmers
			GameState.add_glimmers(item_count)
			var text := message if message != "" else "You found %d Glimmers!" % item_count
			if room < item_count:
				text += " Your wallet is full, though..."
			GameState.say(text)
		Contents.ITEM:
			Audio.jingle(&"item_fanfare")
			GameState.give_item(item_id, item_count)
			var data := GameState.get_item(item_id)
			var ammo: String = data.get("ammo", "")
			if ammo != "" and GameState.item_count(StringName(ammo)) == 0:
				GameState.give_item(StringName(ammo), STARTER_AMMO)   # a bow comes with arrows
			var what: String = data.get("name", String(item_id))
			if item_count > 1:
				what = "%d %s" % [item_count, what]
			GameState.say(message if message != "" else "You got %s! %s" % [what, data.get("description", "")])
		_:
			if message != "":
				GameState.say(message)
