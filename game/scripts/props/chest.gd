class_name Chest
extends StaticBody2D
## Treasure chest. Hidden chests appear when reveal() is called (switch target:
## open() is an alias). Interact to open; gives `contents`.

## Emitted once the contents are taken (a secret or a mana charm can watch it).
signal looted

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
	# The world stops while the lid opens and Kiana shows off the treasure.
	var was_paused := get_tree().paused
	get_tree().paused = true
	var player := get_tree().get_first_node_in_group(&"player")
	if player and player.has_method(&"lock"):
		player.lock(true)
	sprite.process_mode = Node.PROCESS_MODE_ALWAYS
	sprite.play(&"default")
	Audio.sfx(&"chest_open")
	await _wait(LID_TIME)
	_light_burst()
	await _wait(0.45)
	sprite.pause()
	sprite.process_mode = Node.PROCESS_MODE_INHERIT
	get_tree().paused = was_paused
	var got := _take_contents()
	looted.emit()
	if got.is_empty():
		if player and player.has_method(&"lock"):
			player.lock(false)
		if message != "":
			GameState.say(message)
		return
	var ig := ItemGet.play(self, got["icon"], got["text"], {"jingle": got.get("jingle", &"item_fanfare"), "step_from": global_position})
	await ig.finished


const LID_TIME := 0.5


## Gives the chest's contents and returns what to hold up: {icon, text, jingle}.
func _take_contents() -> Dictionary:
	match contents:
		Contents.SMALL_KEY:
			Audio.quiet_for(0.05)   # its jingle plays while Kiana holds it up
			GameState.add_key()
			return {"icon": KEY_ICON, "text": message if message != "" else "You found a small key! It opens a locked door in this dungeon.",
				"jingle": &"key_get"}
		Contents.HEART_CONTAINER:
			Audio.quiet_for(0.05)
			GameState.add_heart_container()
			return {"icon": HEART_ICON, "text": message if message != "" else "A Heart Container! Kiana feels stronger.",
				"jingle": &"heart_container"}
		Contents.GLIMMERS:
			var room := GameState.max_glimmers - GameState.glimmers
			GameState.add_glimmers(item_count)
			var text := message if message != "" else "You found %d Glimmers!" % item_count
			if room < item_count:
				text += " Your wallet is full, though..."
			return {"icon": GLIMMER_ICON, "text": text}
		Contents.ITEM:
			GameState.give_item(item_id, item_count)
			var data := GameState.get_item(item_id)
			var ammo: String = data.get("ammo", "")
			if ammo != "" and GameState.item_count(StringName(ammo)) == 0:
				GameState.give_item(StringName(ammo), STARTER_AMMO)   # a bow comes with arrows
			var what: String = data.get("name", String(item_id))
			if item_count > 1:
				what = "%d %s" % [item_count, what]
			return {"icon": ItemGet.icon_for(item_id),
				"text": message if message != "" else "You got %s! %s" % [what, data.get("description", "")]}
	return {}


const KEY_ICON := preload("res://assets/ui/item_get/small_key.png")
const HEART_ICON := preload("res://assets/ui/item_get/heart_container.png")
const GLIMMER_ICON := preload("res://assets/ui/item_get/glimmers.png")


## Rays of light fanning up out of the open chest, plus a sparkle.
func _light_burst() -> void:
	var burst := ChestLight.new()
	burst.position = Vector2(0, -12)
	add_child(burst)
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		var fx: Node = vfx.spawn(&"collect-burst", global_position + Vector2(0, -14), 0.0)
		if fx:
			fx.process_mode = Node.PROCESS_MODE_ALWAYS


func _wait(t: float) -> void:
	await get_tree().create_timer(t, true, false, true).timeout
