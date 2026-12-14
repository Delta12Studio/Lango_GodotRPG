class_name QuestKillGroup
extends Node
## Moves `quest_id` on from `stage` once every enemy in `enemies` is defeated
## (Bram's cabbage-patch slimes). The enemies are only in the world while the quest
## is at `stage`: before Kiana takes the job, and after it is done, the field is calm.

@export var quest_id: StringName = &""
@export var stage: int = 0
@export var enemies: Array[NodePath] = []
@export var flag: StringName = &""
@export_multiline var message: String = ""

var _left := 0
var _parked: Array = []   ## [enemy, parent] taken out of the tree while the quest isn't at `stage`


func _ready() -> void:
	for p in enemies:
		var e := get_node_or_null(p)
		if e and e.has_signal(&"died"):
			_left += 1
			e.died.connect(_on_died, CONNECT_ONE_SHOT)
			_parked.append([e, e.get_parent()])
	GameState.quest_updated.connect(func(_q, _s, _c): _sync.call_deferred())
	_sync.call_deferred()


func _exit_tree() -> void:
	for pair in _parked:   # free the enemies that are out of the tree with the area
		if is_instance_valid(pair[0]) and not pair[0].is_inside_tree():
			pair[0].queue_free()


func is_on_stage() -> bool:
	return GameState.is_quest_active(quest_id) and GameState.quest_stage(quest_id) == stage \
			and not (flag != &"" and GameState.get_flag(flag))


func _sync() -> void:
	var on := is_on_stage()
	for pair in _parked:
		if not is_instance_valid(pair[0]):
			continue   # defeated
		var e: Node = pair[0]
		if on and not e.is_inside_tree():
			pair[1].add_child(e)
		elif not on and e.is_inside_tree():
			pair[1].remove_child(e)


func _on_died(_e: Node) -> void:
	_left -= 1
	if _left > 0:
		return
	if not is_on_stage():
		return
	if flag != &"":
		GameState.set_flag(flag)
	GameState.advance_quest(quest_id)
	if message != "":
		GameState.say(message)
