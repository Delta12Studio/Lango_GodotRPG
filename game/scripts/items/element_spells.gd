class_name ElementSpells
extends RefCounted
## The element combo table: which spell a queue of 1 to 3 elements makes, its damage,
## cooldown and what it does. Order never matters: a set is keyed by its elements sorted
## as F I L E W (Fire, Ice, Lightning, Earth, Water), e.g. "FEW" = Steam rock.
## Damage is in sword units (a sword tap deals 2). Tuning table: STUDIO.md "Element magic".

enum E { FIRE, ICE, LIGHTNING, EARTH, WATER }
enum Kind { ROCK, ARC, SHARDS, SPRAY }

const LETTERS := ["F", "I", "L", "E", "W"]
const ELEMENT_NAMES := ["Fire", "Ice", "Lightning", "Earth", "Water"]
const COLORS := [Color("#ff8a3d"), Color("#8fe3ff"), Color("#fff07a"), Color("#c9a26b"), Color("#4f9dff")]
## Queuing one of these removes the other instead.
const OPPOSITE := {E.FIRE: E.ICE, E.ICE: E.FIRE, E.LIGHTNING: E.EARTH, E.EARTH: E.LIGHTNING}

const NAMES := {
	"F": "Fire", "I": "Ice", "L": "Lightning", "E": "Earth", "W": "Water",
	"FF": "Wide flames", "II": "Ice fan", "LL": "Chain lightning", "EE": "Big rock", "WW": "Strong jet",
	"FW": "Steam", "IW": "Frost spray", "FL": "Burning arc", "IL": "Freezing arc",
	"FE": "Fire rock", "IE": "Ice rock", "EW": "Mud rock",
	"FFF": "Inferno", "III": "Glacier", "LLL": "Storm", "EEE": "Boulder", "WWW": "Tidal wave",
	"FWW": "Scalding steam", "IWW": "Frost flood", "FEE": "Magma boulder", "IEE": "Glacier rock",
	"FEW": "Steam rock", "FFL": "Blazing arc", "FFE": "Lava rock", "FFW": "Hot steam",
	"FLL": "Fire storm", "IIL": "Frost arc", "IIE": "Frozen rock", "IIW": "Deep frost",
	"ILL": "Ice storm", "IEW": "Slush rock", "EEW": "Mud boulder", "EWW": "Swamp rock",
}
## Forward damage (sprays: total over the spray; shards: per shard).
const FORWARD := {
	"F": 4, "I": 3, "L": 3, "E": 5, "W": 1,
	"FF": 8, "II": 3, "LL": 5, "EE": 9, "WW": 2, "FW": 6, "IW": 4, "FL": 4, "IL": 4,
	"FE": 5, "IE": 5, "EW": 4,
	"FFF": 12, "III": 9, "LLL": 9, "EEE": 14, "WWW": 3, "FWW": 9, "IWW": 6, "FEE": 10,
	"IEE": 10, "FEW": 8,
}
const AREA := {
	"F": 3, "I": 2, "L": 3, "E": 3, "W": 1,
	"FF": 6, "II": 4, "LL": 5, "EE": 6, "WW": 2, "FW": 4, "IW": 3, "FL": 4, "IL": 4,
	"FE": 4, "IE": 4, "EW": 3,
	"FFF": 9, "III": 6, "LLL": 7, "EEE": 10, "WWW": 3, "FWW": 7, "IWW": 5, "FEE": 8,
	"IEE": 8, "FEW": 6,
}
const COOLDOWN := {
	"F": 2.0, "I": 2.0, "L": 2.5, "E": 2.5, "W": 1.5,
	"FF": 3.5, "II": 3.5, "LL": 4.0, "EE": 4.5, "WW": 2.5, "FW": 3.0, "IW": 3.5, "FL": 4.0,
	"IL": 4.0, "FE": 3.5, "IE": 3.5, "EW": 3.0,
	"FFF": 7.0, "III": 8.0, "LLL": 8.0, "EEE": 9.0, "WWW": 6.0, "FWW": 6.0, "IWW": 7.0,
	"FEE": 8.0, "IEE": 8.0, "FEW": 7.0,
}
## Arena-only forward, radial and recharge budgets. The third value also
## gates self-casting. Shard damage is per projectile, spray is per channel.
const ARSENAL := {
	"F": [3, 2, 2.0],
	"I": [2, 1, 2.0],
	"L": [4, 3, 2.5],
	"E": [3, 2, 2.5],
	"W": [1, 1, 2.5],
	"FF": [6, 4, 3.5],
	"II": [2, 3, 3.5],
	"LL": [6, 5, 4.0],
	"EE": [6, 5, 4.5],
	"WW": [2, 2, 3.0],
	"FW": [4, 3, 3.0],
	"IW": [3, 3, 3.5],
	"FL": [5, 4, 4.0],
	"IL": [4, 3, 4.0],
	"FE": [4, 3, 3.5],
	"IE": [3, 3, 3.5],
	"EW": [2, 2, 3.0],
	"FFF": [9, 7, 7.0],
	"III": [5, 4, 8.0],
	"LLL": [11, 9, 8.0],
	"EEE": [9, 7, 9.0],
	"WWW": [3, 3, 6.0],
	"FWW": [6, 5, 6.0],
	"IWW": [4, 4, 7.0],
	"FEE": [7, 6, 8.0],
	"IEE": [6, 5, 8.0],
	"FEW": [5, 4, 7.0],
	"FFL": [7, 6, 7.0],
	"FFE": [8, 6, 7.0],
	"FFW": [6, 5, 7.0],
	"FLL": [8, 7, 7.0],
	"IIL": [5, 4, 7.0],
	"IIE": [5, 4, 7.0],
	"IIW": [4, 4, 7.0],
	"ILL": [7, 6, 7.0],
	"IEW": [4, 3, 7.0],
	"EEW": [5, 4, 7.0],
	"EWW": [4, 4, 7.0],
}
const TRIPLE_COOLDOWN := 7.0
const IMBUE_TIME := [6.0, 8.0, 10.0]
const AREA_RADIUS := [40.0, 66.0, 104.0]
const SPRAY_TIME := [0.8, 1.2, 1.5]


static func key_of(elements: Array) -> String:
	var sorted := elements.duplicate()
	sorted.sort()
	var k := ""
	for e in sorted:
		k += LETTERS[e]
	return k


static func elements_of(key: String) -> Array[int]:
	var out: Array[int] = []
	for c in key:
		out.append(LETTERS.find(c))
	return out


## Every valid set, singles first (38 in all).
static func all_keys() -> PackedStringArray:
	var out := PackedStringArray()
	for size in [1, 2, 3]:
		for k in _combos(size, 0):
			if valid(elements_of(k)):
				out.append(k)
	return out


static func _combos(size: int, start: int) -> PackedStringArray:
	var out := PackedStringArray()
	if size == 0:
		out.append("")
		return out
	for e in range(start, 5):
		for rest in _combos(size - 1, e):
			out.append(LETTERS[e] + rest)
	return out


## No opposites and never Water with Lightning.
static func valid(elements: Array) -> bool:
	if elements.is_empty() or elements.size() > 3:
		return false
	for a in elements:
		if OPPOSITE.has(a) and elements.has(OPPOSITE[a]):
			return false
	return not (elements.has(E.WATER) and elements.has(E.LIGHTNING))


static func counts(key: String) -> Array[int]:
	var c: Array[int] = [0, 0, 0, 0, 0]
	for e in elements_of(key):
		c[e] += 1
	return c


static func kind(key: String) -> Kind:
	var c := counts(key)
	if c[E.EARTH] > 0:
		return Kind.ROCK
	if c[E.LIGHTNING] > 0:
		return Kind.ARC
	if c[E.ICE] > 0 and c[E.WATER] == 0:
		return Kind.SHARDS
	return Kind.SPRAY


static func spell_name(key: String) -> String:
	return NAMES.get(key, key)


static func cooldown(key: String) -> float:
	if GameMode.is_arena() and ARSENAL.has(key):
		return ARSENAL[key][2]
	return COOLDOWN.get(key, TRIPLE_COOLDOWN)


static func forward_damage(key: String) -> int:
	if GameMode.is_arena() and ARSENAL.has(key):
		return ARSENAL[key][0]
	return _lookup(FORWARD, key)


static func area_damage(key: String) -> int:
	if GameMode.is_arena() and ARSENAL.has(key):
		return ARSENAL[key][1]
	return _lookup(AREA, key)


## Three-element sets without their own entry: 1.6x the strongest pair inside them.
static func _lookup(table: Dictionary, key: String) -> int:
	if table.has(key):
		return table[key]
	var best := 0
	for skip in key.length():
		var pair := key.substr(0, skip) + key.substr(skip + 1)
		best = maxi(best, table.get(pair, 0))
	return roundi(best * 1.6)


## The element a set is drawn and tinted as (rock first, then lightning, ice, fire, water).
static func dominant(key: String) -> int:
	var c := counts(key)
	for e in [E.EARTH, E.LIGHTNING, E.ICE, E.FIRE, E.WATER]:
		if c[e] > 0 and (e != E.WATER or key.length() == c[E.WATER]):
			return e
	return E.WATER


static func is_steam(key: String) -> bool:
	var c := counts(key)
	return c[E.FIRE] > 0 and c[E.WATER] > 0


static func is_frost(key: String) -> bool:
	var c := counts(key)
	return c[E.ICE] > 0 and c[E.WATER] > 0


## Number of extra foes an arc jumps to.
static func chains(key: String) -> int:
	return [0, 1, 3, 5][counts(key)[E.LIGHTNING]]


## Short line for the combo list.
static func describe(key: String) -> String:
	var special := {
		"FFF":"growing fire cone", "III":"spike wave", "LLL":"storm pulses", "EEE":"rolling quake",
		"WWW":"tidal push", "FWW":"pressure geysers", "IWW":"freezing surge", "FEE":"lava fragments",
		"IEE":"ice trail", "FEW":"steam burst", "FFL":"fire arc blasts", "FFE":"falling meteor",
		"FFW":"steam vents", "FLL":"fire storm", "IIL":"freezing blasts", "IIE":"icicle shards",
		"IIW":"ice vents", "ILL":"shatter storm", "IEW":"avalanche", "EEW":"mud roller", "EWW":"swamp trap",
	}
	if special.has(key):
		return "%s %d" % [special[key], forward_damage(key)]
	var c := counts(key)
	var bits: PackedStringArray = []
	match kind(key):
		Kind.ROCK: bits.append("rock %d" % forward_damage(key))
		Kind.ARC: bits.append("arc %d, jumps %d" % [forward_damage(key), chains(key)])
		Kind.SHARDS: bits.append("%d shard%s %d" % [[1, 3, 5][c[E.ICE] - 1], "" if c[E.ICE] == 1 else "s", forward_damage(key)])
		Kind.SPRAY: bits.append("spray %d" % forward_damage(key))
	if c[E.FIRE] > 0 and c[E.WATER] == 0:
		bits.append("burn")
	if c[E.WATER] > 0:
		bits.append("wet")
	if c[E.ICE] > 0:
		bits.append("freeze" if c[E.ICE] >= 2 or c[E.WATER] > 0 else "chill")
	if c[E.LIGHTNING] > 0:
		bits.append("shock")
	return ", ".join(bits)
