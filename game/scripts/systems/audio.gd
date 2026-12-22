extends Node
## Audio autoload ("Audio"): every sound effect and music track in the game.
##
##   Audio.sfx(&"sword_swing")              # one-shot from res://assets/audio/sfx/<name>.wav
##   Audio.sfx(&"hit", 1.2)                 # with a pitch
##   Audio.music(&"forest")                 # cross-fades to res://assets/audio/music/<name>.ogg (loops)
##   Audio.push_music(&"boss") / Audio.pop_music()   # a fight takes over, then the area track comes back
##   Audio.jingle(&"item_fanfare")          # a sound that ducks the music while it plays
##
## Area music: main.gd calls enter_area(area). The track is the area's `music` export, else
## AREA_MUSIC by scene file name; `room_music` ({Vector2i: &"track"}) on an area overrides it per room.
## Volumes: the "Music" and "SFX" buses (default_bus_layout.tres), set from SaveManager settings.
## UI sounds are automatic: every Button plays ui_move on focus and ui_select on press
## (set meta "silent" on a control to opt out). All audio is made by tools/make_sfx.py and
## tools/make_music.py (CC0, see CREDITS.md).

const SFX_DIR := "res://assets/audio/sfx/"
const MUSIC_DIR := "res://assets/audio/music/"
const VOICES := 20
const FADE := 0.8

## Music per area scene file name (substring match). An area's own `music` export wins.
const AREA_MUSIC := {
	"overworld": &"forest", "forest": &"forest", "sandbox": &"forest",
	"dungeon": &"shrine", "shrine": &"shrine", "temple": &"shrine",
	"village": &"village", "town": &"village",
	"desert": &"desert", "dune": &"desert",
}

## Mix per sound: db (volume), pitch (random spread, +/-), gap (seconds before the same sound can play again).
const MIX := {
	&"sword_swing": {db = -4.0, pitch = 0.08},
	&"sword_swing_heavy": {db = -3.0, pitch = 0.05},
	&"sword_charge": {db = -10.0},
	&"charge_ready": {db = -6.0},
	&"spin_attack": {db = -2.0},
	&"sword_wave": {db = -8.0, pitch = 0.05},
	&"sword_clang": {db = -6.0, pitch = 0.06, gap = 0.06},
	&"hit": {db = -3.0, pitch = 0.1, gap = 0.03},
	&"hit_heavy": {db = -2.0, pitch = 0.06, gap = 0.03},
	&"enemy_die": {db = -4.0, pitch = 0.06},
	&"kiana_hurt": {db = -3.0, pitch = 0.04},
	&"low_health": {db = -14.0},
	&"dash": {db = -8.0, pitch = 0.08},
	&"shield_up": {db = -10.0, pitch = 0.05, gap = 0.15},
	&"shield_block": {db = -4.0, pitch = 0.05, gap = 0.05},
	&"bow_draw": {db = -8.0},
	&"arrow_shoot": {db = -6.0, pitch = 0.05},
	&"arrow_hit": {db = -8.0, pitch = 0.08, gap = 0.03},
	&"bomb_place": {db = -6.0},
	&"explosion": {db = -1.0, pitch = 0.05, gap = 0.05},
	&"explosion_small": {db = -5.0, pitch = 0.1, gap = 0.08},
	&"bush_cut": {db = -6.0, pitch = 0.12, gap = 0.03},
	&"rock_break": {db = -3.0},
	&"pickup_glimmer": {db = -8.0, gap = 0.05},
	&"pickup_heart": {db = -6.0, gap = 0.05},
	&"pickup_item": {db = -7.0, gap = 0.05},
	&"key_get": {db = -5.0},
	&"chest_open": {db = -4.0},
	&"door_open": {db = -5.0},
	&"door_slam": {db = -3.0},
	&"switch_press": {db = -5.0},
	&"push_block": {db = -7.0, gap = 0.2},
	&"brazier_light": {db = -6.0},
	&"warp": {db = -7.0},
	&"stairs": {db = -6.0},
	&"splash": {db = -7.0, pitch = 0.1},
	&"sand_sink": {db = -12.0, pitch = 0.1, gap = 0.2},
	&"slime_hop": {db = -16.0, pitch = 0.15, gap = 0.12},
	&"slime_squish": {db = -8.0, pitch = 0.1},
	&"bat_screech": {db = -14.0, pitch = 0.1, gap = 0.4},
	&"boar_grunt": {db = -8.0, pitch = 0.1, gap = 0.3},
	&"wolf_howl": {db = -8.0, gap = 1.0},
	&"wolf_snarl": {db = -8.0, pitch = 0.08, gap = 0.3},
	&"boss_roar": {db = -1.0},
	&"boss_grunt": {db = -5.0, pitch = 0.08, gap = 0.15},
	&"boss_smash": {db = -1.0, pitch = 0.04},
	&"boss_step": {db = -10.0, pitch = 0.1, gap = 0.12},
	&"boss_leap": {db = -4.0},
	&"boss_crash": {db = -1.0},
	&"rock_land": {db = -12.0, pitch = 0.15, gap = 0.04},
	&"alert": {db = -8.0},
	&"boss_defeat": {db = -2.0},
	&"ui_move": {db = -12.0, gap = 0.04},
	&"ui_select": {db = -9.0, gap = 0.05},
	&"ui_back": {db = -9.0, gap = 0.05},
	&"ui_error": {db = -10.0, gap = 0.1},
	&"pause_open": {db = -9.0},
	&"pause_close": {db = -9.0},
	&"text_blip": {db = -16.0, pitch = 0.04, gap = 0.045},
	&"dialogue_next": {db = -10.0, gap = 0.05},
	&"save_chime": {db = -8.0},
	&"quest_update": {db = -6.0},
	&"buy": {db = -6.0},
	&"start_game": {db = -6.0},
}
## Sounds that duck the music while they play.
const JINGLES := [&"item_fanfare", &"heart_container", &"secret", &"victory", &"kiana_fall", &"key_get"]

var _voices: Array[AudioStreamPlayer] = []
var _next_voice := 0
var _cache := {}                 # StringName -> AudioStream (null = missing)
var _last_played := {}           # StringName -> msec
var _music: Array[AudioStreamPlayer] = []
var _music_on := 0               # index into _music of the audible player
var _track := &""                # what is playing
var _base_track := &""           # what the area wants
var _stack: Array[StringName] = []
var _music_tween: Tween
var _duck_tween: Tween
var _area: Node
var _quiet_until := 0
var _health := -1
var _max_health := -1
var _keys := -1
var _glimmers := -1
var _low_timer := 0.0


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ensure_buses()
	for i in VOICES:
		var p := AudioStreamPlayer.new()
		p.bus = &"SFX"
		add_child(p)
		_voices.append(p)
	for i in 2:
		var m := AudioStreamPlayer.new()
		m.bus = &"Music"
		m.volume_db = -80.0
		add_child(m)
		_music.append(m)
	get_tree().node_added.connect(_on_node_added)
	var gs := get_node_or_null(^"/root/GameState")
	if gs:
		gs.health_changed.connect(_on_health)
		gs.keys_changed.connect(_on_keys)
		if gs.has_signal(&"glimmers_changed"):
			gs.glimmers_changed.connect(_on_glimmers)
		if gs.has_signal(&"quest_updated"):
			gs.quest_updated.connect(_on_quest)
		gs.player_died.connect(_on_player_died)
	var sm := get_node_or_null(^"/root/SaveManager")
	if sm and sm.has_method(&"apply_settings"):
		sm.apply_settings()   # buses exist now: apply the saved volumes


func _exit_tree() -> void:
	if _music_tween:
		_music_tween.kill()
	if _duck_tween:
		_duck_tween.kill()
	var had_audio := false
	for p in _voices + _music:
		had_audio = had_audio or p.stream != null
		p.stop()
		p.stream = null
	_cache.clear()
	if had_audio:
		# stop() is consumed by the mixer, not synchronously. Let it retire
		# effects and both sides of a crossfade before AudioServer shuts down.
		# Bound the wait in case the audio device was disconnected.
		var deadline := Time.get_ticks_msec() + 100
		var last_mix := AudioServer.get_time_since_last_mix()
		var mixes := 0
		while mixes < 2 and Time.get_ticks_msec() < deadline:
			OS.delay_msec(1)
			var age := AudioServer.get_time_since_last_mix()
			if age < last_mix:
				mixes += 1
			last_mix = age


# ------------------------------------------------------------------ sound effects

## Sound cooldowns use wall time. Pitch variance must never advance combat RNG.
var _pitch_rng := RandomNumberGenerator.new()


## Plays a one-shot sound. pitch multiplies the per-sound random spread.
func sfx(sound: StringName, pitch := 1.0, volume_db := 0.0) -> void:
	var stream := _load(SFX_DIR, sound, "wav")
	if stream == null:
		return
	var mix: Dictionary = MIX.get(sound, {})
	var now := Time.get_ticks_msec()
	if now - int(_last_played.get(sound, -100000)) < int(float(mix.get("gap", 0.025)) * 1000.0):
		return
	_last_played[sound] = now
	var p := _free_voice()
	p.stream = stream
	var spread := float(mix.get("pitch", 0.0))
	p.pitch_scale = pitch * (1.0 + _pitch_rng.randf_range(-spread, spread))
	p.volume_db = float(mix.get("db", -6.0)) + volume_db
	p.play()
	if sound in JINGLES:
		_duck(stream.get_length() / p.pitch_scale)


## A sound that ducks the music while it plays (item get, puzzle solved...).
func jingle(sound: StringName) -> void:
	sfx(sound)


func has_sound(sound: StringName) -> bool:
	return _load(SFX_DIR, sound, "wav") != null


## True for the first moments of an area (loading, respawn): pickups and counters stay quiet.
func is_quiet() -> bool:
	return Time.get_ticks_msec() < _quiet_until


func quiet_for(seconds_: float) -> void:
	_quiet_until = maxi(_quiet_until, Time.get_ticks_msec() + int(seconds_ * 1000.0))


func _free_voice() -> AudioStreamPlayer:
	for i in VOICES:
		var p := _voices[(_next_voice + i) % VOICES]
		if not p.playing:
			_next_voice = (_next_voice + i + 1) % VOICES
			return p
	var oldest := _voices[_next_voice]
	_next_voice = (_next_voice + 1) % VOICES
	return oldest


func _load(dir: String, sound: StringName, ext: String) -> AudioStream:
	var key := dir + String(sound)
	if _cache.has(key):
		return _cache[key]
	var path := "%s%s.%s" % [dir, sound, ext]
	var s: AudioStream = load(path) if ResourceLoader.exists(path) else null
	if s == null and sound != &"":
		push_warning("Audio: no sound '%s'" % path)
	_cache[key] = s
	return s


# ------------------------------------------------------------------ music

## Cross-fades to a track (file name in assets/audio/music). &"" fades out.
func music(track: StringName, fade := FADE) -> void:
	_base_track = track
	if _stack.is_empty():
		_play_track(track, fade)


## A fight (or a cutscene) takes over the music until pop_music().
func push_music(track: StringName, fade := 0.4) -> void:
	_stack.append(track)
	_play_track(track, fade)


func pop_music(fade := FADE) -> void:
	if not _stack.is_empty():
		_stack.pop_back()
	_play_track(_stack.back() if not _stack.is_empty() else _base_track, fade)


func clear_music_stack() -> void:
	_stack.clear()


func current_track() -> StringName:
	return _track


func stop_music(fade := FADE) -> void:
	_stack.clear()
	music(&"", fade)


func _play_track(track: StringName, fade: float) -> void:
	if track == _track:
		return
	_track = track
	var old := _music[_music_on]
	_music_on = 1 - _music_on
	var new := _music[_music_on]
	if _music_tween:
		_music_tween.kill()
	_music_tween = create_tween().set_parallel(true)
	_music_tween.tween_interval(fade)   # never empty, even when nothing is fading
	var stream := _load(MUSIC_DIR, track, "ogg") if track != &"" else null
	# The dummy mixer can retain a looping Ogg on exit, even with a real display
	# during screenshot tests. Only start playback on an actual audio driver.
	if stream == null or AudioServer.get_driver_name() == "Dummy":
		new.stop()
	else:
		if stream is AudioStreamOggVorbis:
			(stream as AudioStreamOggVorbis).loop = true
		new.stream = stream
		new.volume_db = -40.0
		new.play()
		_music_tween.tween_property(new, "volume_db", 0.0, fade).set_trans(Tween.TRANS_SINE)
	if old.playing:
		_music_tween.tween_property(old, "volume_db", -60.0, fade)
		_music_tween.chain().tween_callback(old.stop)
	else:
		old.stop()


func _duck(time: float) -> void:
	var bus := AudioServer.get_bus_index(&"Music")
	if bus == -1:
		return
	var fx := _duck_amp()
	if _duck_tween:
		_duck_tween.kill()
	_duck_tween = create_tween()
	_duck_tween.tween_method(_set_duck, fx.volume_db, -14.0, 0.12)
	_duck_tween.tween_interval(maxf(time - 0.3, 0.1))
	_duck_tween.tween_method(_set_duck, -14.0, 0.0, 0.8)


func _duck_amp() -> AudioEffectAmplify:
	var bus := AudioServer.get_bus_index(&"Music")
	for i in AudioServer.get_bus_effect_count(bus):
		var e := AudioServer.get_bus_effect(bus, i)
		if e is AudioEffectAmplify:
			return e
	var amp := AudioEffectAmplify.new()
	AudioServer.add_bus_effect(bus, amp)
	return amp


func _set_duck(db: float) -> void:
	_duck_amp().volume_db = db


# ------------------------------------------------------------------ areas

## Called by main.gd once an area is in and Kiana stands in it.
func enter_area(area: Node) -> void:
	quiet_for(0.6)
	_stack.clear()
	if is_instance_valid(_area) and _area.has_signal(&"room_changed") \
			and _area.room_changed.is_connected(_on_room_changed):
		_area.room_changed.disconnect(_on_room_changed)
	_area = area
	if area.has_signal(&"room_changed"):
		area.room_changed.connect(_on_room_changed)
	music(track_for(area, area.get(&"current_room") if area.get(&"current_room") != null else Vector2i.ZERO))


func track_for(area: Node, room: Vector2i) -> StringName:
	var rm = area.get(&"room_music")
	if rm is Dictionary and rm.has(room):
		return rm[room]
	var own = area.get(&"music")
	if own is StringName and own != &"" or own is String and own != "":
		return StringName(own)
	var file := area.scene_file_path.get_file().to_lower()
	for key in AREA_MUSIC:
		if file.contains(key):
			return AREA_MUSIC[key]
	return &"forest"


func _on_room_changed(room: Vector2i) -> void:
	if is_instance_valid(_area):
		music(track_for(_area, room))


# ------------------------------------------------------------------ game state cues

func _on_health(health: int, max_health: int) -> void:
	var was := _health
	var was_max := _max_health
	_health = health
	_max_health = max_health
	if was < 0 or is_quiet() or not _in_game():
		return
	if max_health > was_max and was_max > 0:
		jingle(&"heart_container")
	elif health > was and was > 0:
		sfx(&"pickup_heart")


func _on_keys(keys: int) -> void:
	var was := _keys
	_keys = keys
	if was >= 0 and keys > was and not is_quiet() and _in_game():
		jingle(&"key_get")


func _on_glimmers(amount: int) -> void:
	var was := _glimmers
	_glimmers = amount
	if was < 0 or is_quiet() or not _in_game():
		return
	if amount > was:
		sfx(&"pickup_glimmer")
	elif amount < was:
		sfx(&"buy")


func _on_quest(_id: StringName, _stage: int, _completed: bool) -> void:
	if not is_quiet() and _in_game():
		sfx(&"quest_update")


func _on_player_died() -> void:
	_stack.clear()
	_play_track(&"", 0.3)
	_track = &""
	jingle(&"kiana_fall")


func _in_game() -> bool:
	return get_tree().get_first_node_in_group(&"player") != null


func _process(delta: float) -> void:
	# a soft heartbeat beep while Kiana is down to her last heart
	if _health > 0 and _health <= 2 and _max_health > 2 and _in_game() and not get_tree().paused:
		_low_timer -= delta
		if _low_timer <= 0.0:
			_low_timer = 1.1
			sfx(&"low_health")
	else:
		_low_timer = 0.4


# ------------------------------------------------------------------ automatic UI sounds

func _on_node_added(n: Node) -> void:
	if n is BaseButton:
		var b := n as BaseButton
		b.focus_entered.connect(_ui_focus.bind(b))
		b.pressed.connect(_ui_press.bind(b))
	elif n is Range and n is Control:
		(n as Range).value_changed.connect(func(_v): if not n.has_meta(&"silent"): sfx(&"ui_move"))


func _ui_focus(b: Control) -> void:
	if b.has_meta(&"silent") or not b.is_visible_in_tree():
		return
	# no tick for the focus a menu gives itself as it opens
	var t := Time.get_ticks_msec()
	if t - int(_last_played.get(&"ui_select", -1000)) < 120 or t - int(_last_played.get(&"pause_open", -1000)) < 200 \
			or t - int(_last_played.get(&"pause_close", -1000)) < 200:
		return
	sfx(&"ui_move")


func _ui_press(b: Control) -> void:
	if not b.has_meta(&"silent"):
		sfx(&"ui_select")


func _ensure_buses() -> void:
	for bus in [&"Music", &"SFX"]:
		if AudioServer.get_bus_index(bus) == -1:
			AudioServer.add_bus()
			var i := AudioServer.bus_count - 1
			AudioServer.set_bus_name(i, bus)
			AudioServer.set_bus_send(i, &"Master")
