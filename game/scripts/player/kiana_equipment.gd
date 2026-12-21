## Remove baked-in blades from Kiana v2's non-sword poses. These small masks
## follow the original pixel silhouettes, including the two overlapping
## weapons in shield_walk. Coordinates are local to the source texture.
## Apply once to the player's private SpriteFrames, never to the shared .tres.
const IDLE_N := [
	[18,42,7,5, 18,47,5,4], [18,42,7,5, 18,47,5,4],
	[18,42,7,3, 18,45,6,6], [18,41,7,4, 18,45,6,5],
]
const IDLE_S := [
	[42,42,7,10], [42,42,7,10], [42,41,7,11], [42,40,7,12],
]
const SHIELD_WALK_N := [14,41,11,5, 14,46,8,6]
const SHIELD_WALK_S := [42,40,7,6, 43,46,6,6]
const WALK_N_2 := [23,38,3,3, 21,41,4,2, 14,43,9,8]
const MASKS := {
	# Diagonal idle poses are the original 48px rotations.
	"idle_north_east": [[13,35,3,4]],
	"idle_north_west": [[12,33,9,1, 12,34,8,2, 12,36,6,2, 12,38,5,5]],
	"idle_south_east": [[31,34,5,5]],
	"idle_south_west": [[32,32,2,2, 32,34,4,7]],
	"idle_north": IDLE_N, "idle_south": IDLE_S,
	"shield_north": IDLE_N, "shield_south": IDLE_S,
	"shield_walk_north": [SHIELD_WALK_N],
	"shield_walk_south": [SHIELD_WALK_S],
	"walk_north": [
		[23,37,3,1, 22,38,4,2, 21,40,4,1, 20,41,4,1, 14,42,9,9],
		[22,37,3,1, 21,38,4,2, 20,40,4,1, 14,41,9,10],
		WALK_N_2, [13,41,7,3, 13,44,9,7],
		[13,37,10,2, 13,39,9,4, 13,43,8,8],
		[13,36,11,3, 13,39,10,4, 13,43,9,9],
		[13,41,8,3, 13,44,9,8], WALK_N_2,
	],
	"walk_south": [
		[42,39,2,2, 42,41,7,10], [42,40,2,2, 42,42,7,9],
		[42,43,7,9], [42,44,6,6], [], [],
		[42,43,5,3, 43,46,5,6], [42,40,1,2, 42,42,7,10],
	],
	"run_north": [[12,38,10,9], [13,37,9,7], [17,37,5,2], [], [], [46,37,2,1]],
	"run_south": [[45,36,1,1, 44,37,5,6], [45,35,4,6]],
	"dash_north": [
		[25,36,2,2, 23,38,3,2, 22,40,3,2, 14,42,11,3, 14,45,8,6],
		[26,36,1,3, 23,39,3,3, 22,42,3,1, 14,43,10,8],
		[25,45,1,1, 17,46,8,3, 17,49,9,6],
		[27,47,1,1, 25,48,2,1, 19,49,7,3, 19,52,5,5],
	],
	"dash_south": [
		[42,43,9,9], [43,43,1,2, 43,45,7,9],
		[44,46,9,10], [45,49,10,8],
	],
	"hurt_north": [
		[18,41,6,4, 18,45,5,6], [12,40,10,10],
		[9,17,13,9, 17,26,3,1, 18,27,1,1], [12,15,10,9, 19,24,1,1],
	],
	"hurt_south": [[44,41,8,11], [45,41,8,12], [47,42,8,12], [46,42,8,12]],
	"push_north": [
		[18,42,7,9], [18,43,7,8], [21,45,7,7],
		[22,47,7,7], [27,45,2,2, 22,47,6,7], [23,43,5,10],
	],
	"push_south": [
		[43,42,6,9], [44,43,8,8],
		[45,42,9,5], [46,42,9,3], [46,41,9,3], [46,42,9,3],
	],
	"magic_bow_SE": [[40,41,6,2, 41,43,5,1, 42,44,4,2, 43,46,3,1]],
	"magic_bow_SW": [[24,41,6,2, 24,43,5,1, 23,44,5,2, 23,46,4,1]],
}

# The magic library shares poses between clips. Mask each original pose
# consistently wherever it appears. West/east duplicates use pivot x = 34.
const RAISE_S := [
	[42,39,3,3, 42,42,6,8],
	[40,37,5,6, 41,43,6,6],
	[40,37,6,4, 41,41,6,7],
]
const RAISE_N := [[], [47,37,5,4], [46,35,9,4]]
const REACH := [40,41,7,2, 41,43,6,1, 42,44,6,1, 43,45,5,3]
const FORWARD_S := [
	[40,40,3,2, 41,42,7,1, 42,43,6,5],
	REACH,
	REACH,
	REACH,
]
const CAST_POSES := {
	"cast_raise/south": RAISE_S, "cast_raise/S": RAISE_S,
	"cast_raise/north": RAISE_N, "cast_raise/N": RAISE_N,
	"cast_area/SW": [RAISE_S[0], RAISE_S[1], RAISE_S[2], [], [], [], [], IDLE_S[0]],
	"cast_area/NE": [[], RAISE_N[1], RAISE_N[2], [], [], [], [], IDLE_N[0]],
	"cast_charge/south": [RAISE_S[2]], "cast_charge/SW": [RAISE_S[2]],
	"cast_charge/north": [[47,34,8,5]], "cast_charge/NE": [[47,34,8,5]],
	"cast_forward/south": FORWARD_S, "cast_forward/SW": FORWARD_S,
	"cast_hold/south": [FORWARD_S[3]], "cast_hold/SW": [FORWARD_S[3]],
	"cast_forward/north": [[], [], [47,37,1,4], [45,37,5,3]],
	"cast_hold/north": [[], [48,37,1,4]],
	"cast_forward/N": [[21,45,6,5], [], [], []],
	"cast_forward/S": [[42,42,3,2, 42,44,6,7], [], [], []],
	"idle/south": IDLE_S, "idle/north": IDLE_N,
}

static var _textures: Dictionary[Texture2D, Texture2D] = {}


static func apply(library: SpriteFrames) -> void:
	for clip in library.get_animation_names():
		var casting := clip.begins_with("cast_")
		if not casting and not MASKS.has(clip):
			continue
		for i in library.get_frame_count(clip):
			var source := library.get_frame_texture(clip, i)
			if not _textures.has(source):
				var index := i
				var mirror := false
				var masks: Array
				if casting:
					var path := source.resource_path
					var folder := path.get_base_dir()
					var pose := folder.get_base_dir().get_file() + "/" + folder.get_file()
					masks = CAST_POSES.get(pose, [])
					index = path.get_file().get_basename().trim_prefix("frame_").to_int()
					mirror = folder.get_file() in ["SW", "NE"]
				else:
					masks = MASKS[clip]
				if masks.size() == 1:
					index = 0
				if index >= masks.size() or masks[index].is_empty():
					continue
				var image := source.get_image()
				var mask: Array = masks[index]
				for j in range(0, mask.size(), 4):
					var rect := Rect2i(mask[j], mask[j + 1], mask[j + 2], mask[j + 3])
					if mirror:
						rect.position.x = image.get_width() + 1 - rect.end.x
					image.fill_rect(rect, Color.TRANSPARENT)
				_textures[source] = ImageTexture.create_from_image(image)
			library.set_frame(clip, i, _textures[source], library.get_frame_duration(clip, i))
