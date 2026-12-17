extends StaticBody2D
## The guardian practice yard's archery drill, run from the drill board.
##   Drill 1: three straw targets, no time limit (learn to aim).
##   Drill 2: three swinging targets inside `time_2` seconds.
##   Drill 3: a target hidden behind stacked hay, plus two swinging ones, inside `time_3`.
## Each drill sets its flag once (archery_drill_1..3). Drill 3 awards the Big Quiver.

@export var stage_1: Array[NodePath] = []
@export var stage_2: Array[NodePath] = []
@export var stage_3: Array[NodePath] = []
@export var hay: NodePath
@export var time_2 := 14.0
@export var time_3 := 22.0
@export var texture: Texture2D

const FLAGS := [&"archery_drill_1", &"archery_drill_2", &"archery_drill_3"]

var running := -1
var _left := 0.0
var _last_shown := -1


func _ready() -> void:
	add_to_group(&"archery_drill")
	collision_layer = 1
	var cs := CollisionShape2D.new()
	var box := RectangleShape2D.new()
	box.size = Vector2(18, 8)
	cs.shape = box
	cs.position = Vector2(0, -4)
	add_child(cs)
	if texture:
		var s := Sprite2D.new()
		s.texture = texture
		s.offset = Vector2(0, -texture.get_height() * 0.5 + 2)
		add_child(s)
	for i in 3:
		for t in _targets(i):
			t.hit_by_arrow.connect(_on_hit.bind(i))
	_show_stage(_next_stage())


func next_stage() -> int:
	return _next_stage()


func _next_stage() -> int:
	for i in 3:
		if not GameState.get_flag(FLAGS[i]):
			return i
	return 3


func _targets(i: int) -> Array:
	var list: Array = [stage_1, stage_2, stage_3][i]
	var out := []
	for p in list:
		var n := get_node_or_null(p)
		if n:
			out.append(n)
	return out


## Only the next drill's targets stand in the yard.
func _show_stage(i: int) -> void:
	_last_shown = i
	for k in 3:
		for t in _targets(k):
			t.reset()
			t.visible = k == i
			t.active = k == i and running == k
			t.collision_layer = 1 if k == i else 0
	var h := get_node_or_null(hay)
	if h:
		h.restore()
		h.visible = i == 2
		h.get_child(0).set_deferred(&"disabled", i != 2)


func interact(_by: Node) -> void:
	if running >= 0:
		return
	var i := _next_stage()
	if i >= 3:
		GameState.say("Guardian archery drills. All three are marked with your name now.")
		return
	if not GameState.has_item(&"bow"):
		GameState.say("Guardian archery drills, carved on the board: three drills, each harder than the last. You'll need a bow.")
		return
	if i == 2 and not GameState.has_item(&"bomb"):
		GameState.say("Drill three: \"The last target hides. Clear its cover and loose before the sand runs out.\" The hay is packed too tight to cut.")
		return
	_start(i)


func _start(i: int) -> void:
	running = i
	_show_stage(i)
	for t in _targets(i):
		t.active = true
	var h := get_node_or_null(hay)
	if h and i == 2:
		h.restore()
	match i:
		0: _toast("Drill one: knock down all three targets.")
		1:
			_left = time_2
			_toast("Drill two: three swinging targets, %d seconds!" % int(time_2))
		2:
			_left = time_3
			_toast("Drill three: every target, %d seconds!" % int(time_3))
	Audio.sfx(&"alert")


func _physics_process(delta: float) -> void:
	if running < 1:
		return
	var before := ceili(_left)
	_left -= delta
	if ceili(_left) != before and ceili(_left) <= 5 and _left > 0.0:
		Audio.sfx(&"text_blip", 1.4)
	if _left <= 0.0:
		_fail()


func _on_hit(i: int) -> void:
	if running != i:
		return
	for t in _targets(i):
		if not t.down:
			return
	_succeed(i)


func _succeed(i: int) -> void:
	running = -1
	GameState.set_flag(FLAGS[i])
	Audio.sfx(&"secret")
	match i:
		0:
			GameState.add_glimmers(10)
			_toast("Drill one passed! The board pays out 10 Glimmers.")
		1:
			_toast("Drill two passed! Tobi will want to hear about this.")
		2:
			GameState.give_item(&"big_quiver")
			var ig := ItemGet.play(self, ItemGet.icon_for(&"big_quiver"),
				"You got the Big Quiver! You can carry 20 more arrows.")
			if ig:
				await ig.finished
			GameState.give_item(&"arrows", 50)
	_show_stage(_next_stage())


func _fail() -> void:
	var i := running
	running = -1
	Audio.sfx(&"ui_error")
	_toast("Time! Read the board to try again.")
	_show_stage(i)


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast(text)
	else:
		GameState.say(text)
