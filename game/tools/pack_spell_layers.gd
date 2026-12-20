extends SceneTree
## --headless --path game --script res://tools/pack_spell_layers.gd -- <designer's game folder>
## Copy nonempty RGBA rectangles verbatim. Each spell uses one shared texture.
const DEST := "res://assets/vfx/mayhem/"


func _initialize() -> void:
	var source := OS.get_cmdline_user_args()[0]
	var catalog: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(source.path_join("spells.json")))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DEST))
	for id in catalog:
		var record: Dictionary = catalog[id]
		var tiles := []
		var size := Vector2i(record.frame_w, record.frame_h)
		var total := 0
		var layers := {}
		for layer in record.files:
			var sheet := Image.load_from_file(source.path_join(record.files[layer]))
			if not sheet:
				quit(1)
				return
			sheet.convert(Image.FORMAT_RGBA8)
			layers[layer] = []
			for i in int(record.frames):
				var origin := Vector2i(i % int(record.columns), floori(float(i) / record.columns)) * size
				var img := sheet.get_region(Rect2i(origin, size))
				var r := img.get_used_rect()
				var entry := []
				layers[layer].append(entry)
				if r.has_area():
					total += (r.size.x + 2) * (r.size.y + 2)
					tiles.append([img.get_region(r), r, entry])
		tiles.sort_custom(func(a, b): return a[1].size.y > b[1].size.y)
		var width := clampi(ceili(sqrt(total) / 64) * 64, 512, 4096)
		var x := 1
		var y := 1
		var height := 0
		for tile in tiles:
			var rect: Rect2i = tile[1]
			if x + rect.size.x >= width:
				x = 1
				y = height + 1
			tile[2].assign([x, y, rect.size.x, rect.size.y, rect.position.x, rect.position.y])
			x += rect.size.x + 2
			height = maxi(height, y + rect.size.y + 1)
		if height > 4096 or height == 0:
			push_error(id + " atlas height " + str(height))
			quit(1)
			return
		var atlas := Image.create_empty(width, height, false, Image.FORMAT_RGBA8)
		for tile in tiles:
			var dest := Vector2i(tile[2][0], tile[2][1])
			atlas.blit_rect(tile[0], Rect2i(Vector2i.ZERO, tile[1].size), dest)
		if atlas.save_png(DEST + id + ".png") != OK:
			quit(1)
			return
		record.layers = layers
		record.erase("files")
	var file := FileAccess.open(DEST + "spells.json", FileAccess.WRITE)
	file.store_line(JSON.stringify(catalog))
	file.close()
	print("Packed ", catalog.size(), " spells")
	quit()
