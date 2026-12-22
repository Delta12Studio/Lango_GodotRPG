extends RefCounted
## Native pixels for the 2x arena HUD. White glints, brass bevels and plum
## shadows echo the mage's scarf, clasp and coat. All images are cached.
const HEART := [
	"   *****      *****   ",
	"  *+++++*    *+++++*  ",
	" *+=====+*  *+=====+* ",
	"*+=@@@===+**+=======+*",
	"*+@@============@@==+*",
	"*+@=================+*",
	"*+==================+*",
	"*+===============---+*",
	" *+===========-----+* ",
	"  *+========------+*  ",
	"   *+=====-------+*   ",
	"    *+==--------+*    ",
	"     *+--------+*     ",
	"      *+------+*      ",
	"       *+----+*       ",
	"        *+--+*        ",
	"         *++*         ",
	"          **          ",
]
const TRIM := Color("bd884f")
const LIGHT := Color("ffda84")
static var _hearts := {}
static var _items := {}

const ICONS := {
	&"bow": [
		"           y ", "        yyyb ", "      yybbgb ", "    yybb  sg ",
		"  yybb   s g ", " ybb    s  g ", "ygg    s   g ", "   gg s   gb ",
		"     r   gb  ", "    sr  gb   ", "   s  ggb    ", "  s   bg     ",
		" s   gg      ", "s   y        ",
	],
	&"shield": [
		"     yyy     ", "   yygggyy   ", " yygggggggyy ", "yggtttyttttgg",
		"ygtttyyytttdg", "ygttygygyttdg", "ygtygtgtgytdg", " gtyttgttydg ",
		" gtttyyyttdg ", "  gtttgttdg  ", "  gdttgttdg  ", "   gddgddg   ",
		"    ggdgg    ", "      g      ",
	],
	&"hook": [
		"         s   ", "        ss   ", "       sgs   ", "      sgss   ",
		"      gs d  s", "     gs  d ss", "    gs   sssd", "   gsg    dd ",
		"  yggsg      ", "  rrgg       ", " ryrr        ", "ryrr         ",
		" rr          ", "  g          ",
	],
	&"bomb": [
		"           y ", "        bbyry", "       b   y ", "     gggg    ",
		"    yyyyyg   ", "   sssddddd  ", "  sssddddddd ", "  ssdddddddd ",
		"  ddddddddbb ", "  ddddddddbb ", "  dddddddbbb ", "   ddddbbbb  ",
		"    bbbbbb   ", "             ",
	],
}


static func item(id: StringName) -> Texture2D:
	if not _items.has(id):
		var image := Image.create(32, 32, false, Image.FORMAT_RGBA8)
		var inks := {"y": LIGHT, "g": TRIM, "b": Color("683951"), "s": Color("d0ecff"),
				"r": Color("c23a44"), "t": Color("419b77"), "d": Color("41446c")}
		for outline in [true, false]:
			for y in ICONS[id].size():
				var row: String = ICONS[id][y]
				for x in row.length():
					if row[x] == " ":
						continue
					var cell := Rect2i(3 + 2 * x, 2 + 2 * y, 2, 2)
					if outline:
						image.fill_rect(cell.grow(1), Color("140e23"))
					else:
						var ink: Color = inks[row[x]]
						image.fill_rect(cell, ink)
						image.set_pixelv(cell.position, ink.lightened(0.25))
		_items[id] = ImageTexture.create_from_image(image)
	return _items[id]


static func heart(quarters: int) -> Texture2D:
	if not _hearts.has(quarters):
		var image := Image.create(22, 20, false, Image.FORMAT_RGBA8)
		var palette := {"*": Color("210e2a"), "+": Color("fd9970"), "@": Color("fff3ca"),
				"=": Color("fb4056"), "-": Color("b41847")}
		for y in HEART.size():
			for x in HEART[y].length():
				var key: String = HEART[y][x]
				if key == " ":
					continue
				var color: Color = palette[key]
				if x * 4 >= quarters * 22 and key != "*":
					color = Color("896585") if key == "+" else Color("362642")
				image.set_pixel(x, y + 1, color)
		_hearts[quarters] = ImageTexture.create_from_image(image)
	return _hearts[quarters]


static func trim(panel: Control) -> void:
	panel.draw.connect(func():
		var rect := Rect2(Vector2.ZERO, panel.size)
		UIStyle.draw_frame(panel, rect, Color("1e1932"), TRIM)
		panel.draw_rect(Rect2(2, 1, panel.size.x - 4, 1), Color("453250"))
		for x in [1, panel.size.x - 3]:
			for y in [1, panel.size.y - 3]:
				panel.draw_rect(Rect2(x, y, 2, 2), LIGHT))
