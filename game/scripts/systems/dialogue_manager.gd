extends Node
## DialogueManager (autoload): runs branching dialogue stored as JSON in res://data/dialogue/.
## The DialogueBox UI listens to its signals; game code only calls DialogueManager.start("id").
##
## File format (data/dialogue/<id>.json), see data/dialogue/README.md:
## {
##   "start": "greet"                       # or [{"if": "flag:met", "node": "again"}, {"node": "greet"}]
##   "nodes": {
##     "greet": {
##       "speaker": "Mira", "portrait": "res://...png",   # both optional
##       "lines": ["Hello, {player}!", "..."],
##       "actions": [{"set_flag": "met_mira"}],          # run when the node starts
##       "choices": [{"text": "Yes", "next": "yes", "if": "glimmers>=10"}, ...],
##                  ("cancel": true marks the choice that B / Esc goes to: "Back", "Leave")
##       "next": "bye"                                     # when there are no choices; omit to end
##     }
##   }
## }

signal dialogue_started(dialogue_id: String)
## The box shows one page: speaker name, text (BBCode), optional portrait texture path.
signal line_shown(speaker: String, text: String, portrait: String)
## Choices for the current page: Array of {"text": String, "index": int}.
signal choices_shown(choices: Array)
signal dialogue_ended(dialogue_id: String)
## Custom hooks for game code: {"event": "heal_player"} in actions emits this.
signal dialogue_event(event_name: String, args: Dictionary)
## A dialogue asked to open a shop ({"open_shop": "forest_shop"}). The shop UI listens to this.
signal shop_requested(shop_id: String)

const DIALOGUE_DIR := "res://data/dialogue/"

## Pause the game tree while talking, like the classics (the box runs with PROCESS_MODE_ALWAYS).
## The player is also locked via lock(true), as STUDIO.md asks.
var pause_game: bool = true
var player_name: String = "Kiana"

var _active: bool = false
var _dialogue_id: String = ""
var _data: Dictionary = {}
var _node: Dictionary = {}
var _line_index: int = 0
var _visible_choices: Array = []
var _speaker_node: Node = null
var _cache: Dictionary = {}
var _was_paused: bool = false
var _ended_this_frame: bool = false
var _queue: Array = []   # GameState.message lines that arrived while a dialogue was open
var _item_gets: Array = []   # {"item_get": {...}} actions: Kiana holds the item up once the box closes


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	# Signs, chests and pickups call GameState.say(text): show it as a one-page dialogue.
	GameState.message.connect(func(text: String): say([text]))


func is_active() -> bool:
	return _active


## True on the frame a dialogue closed: lets the player's interact handler skip re-opening it.
func just_ended() -> bool:
	return _ended_this_frame


## Starts a dialogue. `speaker` is the NPC node (optional), passed back in dialogue_event args.
func start(dialogue_id: String, speaker: Node = null) -> void:
	if _active:
		return
	if GameMode.is_arena():
		# No dialogue box is loaded. Never pause the game for one, and never leave a caller waiting.
		dialogue_ended.emit.call_deferred(dialogue_id)
		return
	var data := _load(dialogue_id)
	if data.is_empty():
		push_error("DialogueManager: dialogue '%s' not found" % dialogue_id)
		return
	_dialogue_id = dialogue_id
	_data = data
	_speaker_node = speaker
	_active = true
	_lock_player(true)
	if pause_game:
		_was_paused = get_tree().paused
		get_tree().paused = true
	dialogue_started.emit(dialogue_id)
	_goto(_resolve_start(data.get("start", "start")))


## Starts a one-off dialogue from code without a file, e.g. a sign or a chest message.
func say(lines: Array, speaker_name: String = "") -> void:
	if _active:
		_queue.append([lines, speaker_name])
		return
	_cache["__say"] = {"start": "s", "nodes": {"s": {"speaker": speaker_name, "lines": lines}}}
	start("__say")


## Called by the box when the player presses confirm after a page finished typing.
func advance() -> void:
	if not _active or not _visible_choices.is_empty():
		return
	_line_index += 1
	var lines: Array = _node.get("lines", [])
	if _line_index < lines.size():
		_show_line()
		return
	_show_choices_or_continue()


## Called by the box when the player picks a choice (index into the choices_shown array).
func choose(index: int) -> void:
	if not _active or index < 0 or index >= _visible_choices.size():
		return
	var choice: Dictionary = _visible_choices[index]
	_visible_choices = []
	_run_actions(choice.get("actions", []))
	if choice.has("next") and choice["next"] != "":
		_goto(choice["next"])
	else:
		end()


func end() -> void:
	if not _active:
		return
	_active = false
	_visible_choices = []
	if pause_game:
		get_tree().paused = _was_paused
	GameState.guard_menu_input()
	var id := _dialogue_id
	_dialogue_id = ""
	_ended_this_frame = true
	dialogue_ended.emit(id)
	if not _queue.is_empty():
		var next: Array = _queue.pop_front()
		say(next[0], next[1])
		return
	if not _item_gets.is_empty():
		_play_item_gets()
		return
	# Keep Kiana still a moment so the button that closed the box doesn't re-open it.
	await get_tree().create_timer(0.15).timeout
	_ended_this_frame = false
	if not _active:
		_lock_player(false)


func _lock_player(locked: bool) -> void:
	var p := get_tree().get_first_node_in_group(&"player")
	if p and p.has_method(&"lock"):
		p.lock(locked)


# ------------------------------------------------------------------ internals
func _goto(node_id: String) -> void:
	var nodes: Dictionary = _data.get("nodes", {})
	if not nodes.has(node_id):
		push_error("DialogueManager: node '%s' missing in '%s'" % [node_id, _dialogue_id])
		end()
		return
	_node = nodes[node_id]
	_line_index = 0
	_run_actions(_node.get("actions", []))
	if not _active:  # an action may have ended the dialogue (e.g. open_shop)
		return
	if _node.get("lines", []).is_empty():
		_show_choices_or_continue()
	else:
		_show_line()


func _show_line() -> void:
	var lines: Array = _node.get("lines", [])
	line_shown.emit(_format(String(_node.get("speaker", ""))), _format(String(lines[_line_index])),
			String(_node.get("portrait", "")))
	# Choices appear together with the last line of the node.
	if _line_index == lines.size() - 1:
		_offer_choices()


func _offer_choices() -> void:
	_visible_choices = []
	for c in _node.get("choices", []):
		if check_condition(c.get("if", "")):
			_visible_choices.append(c)
	if not _visible_choices.is_empty():
		var out := []
		for i in _visible_choices.size():
			out.append({"text": _format(String(_visible_choices[i].get("text", ""))), "index": i,
					"cancel": bool(_visible_choices[i].get("cancel", false))})
		choices_shown.emit(out)


func _show_choices_or_continue() -> void:
	if _node.get("lines", []).is_empty():
		_offer_choices()
		if not _visible_choices.is_empty():
			return
	elif not _visible_choices.is_empty():
		return
	var next := String(_node.get("next", ""))
	if next != "":
		_goto(next)
	else:
		end()


func _resolve_start(start: Variant) -> String:
	if start is String:
		return start
	for entry in start:
		if check_condition(entry.get("if", "")):
			return String(entry.get("node", ""))
	return ""


func _load(dialogue_id: String) -> Dictionary:
	if _cache.has(dialogue_id):
		return _cache[dialogue_id]
	var path := DIALOGUE_DIR + dialogue_id + ".json"
	if not FileAccess.file_exists(path):
		return {}
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if not parsed is Dictionary:
		push_error("DialogueManager: invalid JSON in %s" % path)
		return {}
	_cache[dialogue_id] = parsed
	return parsed


## Text substitutions: {player}, {glimmers}, {flag:name}.
func _format(text: String) -> String:
	text = text.replace("{player}", player_name)
	text = text.replace("{glimmers}", str(GameState.glimmers))
	var start := text.find("{flag:")
	while start != -1:
		var stop := text.find("}", start)
		if stop == -1:
			break
		var flag := text.substr(start + 6, stop - start - 6)
		text = text.substr(0, start) + str(GameState.get_flag(StringName(flag), "")) + text.substr(stop + 1)
		start = text.find("{flag:")
	return text


# ------------------------------------------------------------------ conditions
## Condition strings, combine with " and ":
##   "flag:x"  "!flag:x"  "item:bow"  "!item:bow"  "glimmers>=10"  "keys>=1"
##   "quest:id=2" (stage)  "quest:id>=1"  "quest_active:id"  "quest_done:id"  "!quest_done:id"
func check_condition(cond: String) -> bool:
	cond = cond.strip_edges()
	if cond == "":
		return true
	if " and " in cond:
		for part in cond.split(" and "):
			if not check_condition(part):
				return false
		return true
	if cond.begins_with("!"):
		return not check_condition(cond.substr(1))
	if cond.begins_with("flag:"):
		return bool(GameState.get_flag(StringName(cond.substr(5))))
	if cond.begins_with("item:"):
		return GameState.has_item(StringName(cond.substr(5)))
	if cond.begins_with("quest_active:"):
		return GameState.is_quest_active(StringName(cond.substr(13)))
	if cond.begins_with("quest_done:"):
		return GameState.is_quest_completed(StringName(cond.substr(11)))
	for op in [">=", "<=", "=", ">", "<"]:
		var at := cond.find(op)
		if at == -1:
			continue
		var lhs := cond.substr(0, at)
		var rhs := int(cond.substr(at + op.length()))
		var value := 0
		if lhs == "glimmers":
			value = GameState.glimmers
		elif lhs == "keys":
			value = GameState.keys
		elif lhs.begins_with("quest:"):
			value = GameState.quest_stage(StringName(lhs.substr(6)))
		elif lhs.begins_with("count:"):
			value = GameState.item_count(StringName(lhs.substr(6)))
		else:
			push_warning("DialogueManager: unknown condition '%s'" % cond)
			return false
		match op:
			">=": return value >= rhs
			"<=": return value <= rhs
			"=": return value == rhs
			">": return value > rhs
			"<": return value < rhs
	push_warning("DialogueManager: unknown condition '%s'" % cond)
	return false


# ------------------------------------------------------------------ actions
## Each action is a one-key dictionary:
##   {"set_flag": "name"} {"clear_flag": "name"} {"give_glimmers": 10} {"take_glimmers": 10}
##   {"give_item": "bow"} {"give_item": {"id": "bomb", "count": 5}} {"give_key": 1}
##   {"start_quest": "id"} {"advance_quest": "id"} {"complete_quest": "id"}
##   {"heal": 99} {"open_shop": "shop_id"} {"save_game": true} {"event": "name", ...args}
##   {"set_max_glimmers": 250} (wallet upgrade) {"add_heart_container": true} {"take_item": "satchel"}
##   {"item_get": {"icon": "res://...png", "text": "You got ...!", "jingle": "item_fanfare"}}
##     (after the box closes Kiana holds the item up and `text` names it; see ItemGet)
func _run_actions(actions: Array) -> void:
	for a in actions:
		if not a is Dictionary:
			continue
		if a.has("if") and not check_condition(a["if"]):
			continue
		if a.has("set_flag"):
			GameState.set_flag(StringName(a["set_flag"]), a.get("value", true))
		if a.has("clear_flag"):
			GameState.set_flag(StringName(a["clear_flag"]), false)
		if a.has("give_glimmers"):
			GameState.add_glimmers(int(a["give_glimmers"]))
		if a.has("take_glimmers"):
			GameState.spend_glimmers(int(a["take_glimmers"]))
		if a.has("give_item"):
			var gi: Variant = a["give_item"]
			if gi is Dictionary:
				GameState.give_item(StringName(gi["id"]), int(gi.get("count", 1)))
			else:
				GameState.give_item(StringName(gi))
		if a.has("give_key"):
			GameState.add_key(int(a["give_key"]))
		if a.has("start_quest"):
			GameState.start_quest(StringName(a["start_quest"]))
		if a.has("advance_quest"):
			GameState.advance_quest(StringName(a["advance_quest"]))
		if a.has("complete_quest"):
			GameState.complete_quest(StringName(a["complete_quest"]))
		if a.has("heal"):
			GameState.heal(int(a["heal"]))
		if a.has("set_max_glimmers"):
			GameState.max_glimmers = maxi(GameState.max_glimmers, int(a["set_max_glimmers"]))
			GameState.glimmers_changed.emit(GameState.glimmers)
		if a.has("add_heart_container"):
			if not _item_gets.is_empty():
				Audio.quiet_for(0.05)   # the item-get moment plays the jingle
			GameState.add_heart_container()
		if a.has("item_get"):
			_item_gets.append(a["item_get"])
		if a.has("take_item"):   # hand a quest item over (removes it from the bag)
			GameState.owned_items.erase(StringName(a["take_item"]))
			GameState.items_changed.emit()
		if a.has("save_game"):
			SaveManager.save_game()
		if a.has("event"):
			var args: Dictionary = a.duplicate()
			args["speaker"] = _speaker_node
			dialogue_event.emit(String(a["event"]), args)
		if a.has("open_shop"):
			end()
			shop_requested.emit(String(a["open_shop"]))


## Runs the item-get moments queued by "item_get" actions, one after another.
func _play_item_gets() -> void:
	while not _item_gets.is_empty():
		var g: Dictionary = _item_gets.pop_front()
		var path: String = g.get("icon", "")
		var icon: Texture2D = load(path) if path != "" and ResourceLoader.exists(path) else null
		var ig := ItemGet.play(self, icon, String(g.get("text", "")), {"jingle": StringName(g.get("jingle", "item_fanfare"))})
		await ig.finished
	_ended_this_frame = false
