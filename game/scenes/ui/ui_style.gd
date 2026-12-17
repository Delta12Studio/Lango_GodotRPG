class_name UIStyle
## Shared look of the minimalist UI (Dec 2026 redesign, STUDIO.md "UI look").
## Colours come from the game palette; frames from tools/make_minimal_ui_art.py; fonts are the
## PixelLab fonts Kiana Clean 12 (body) and Kiana Round 16 (titles). The theme
## (scenes/ui/theme/kiana_theme.tres) holds the same values for Controls; code that draws by
## hand (world map, spell wheel, boss bar) uses these constants.

const INK := Color("#14102a")
const FILL := Color("#1a1c40")
const RAISE := Color("#242856")
const LINE := Color("#384280")
const MUTED := Color("#8c94c4")
const CREAM := Color("#fff6c4")
const GOLD := Color("#ffd65c")
const TEAL := Color("#4ef0d0")
const SCARF := Color("#ed454d")
## Panels are slightly see-through (the Lead Designer's "subtle transparency"); the art itself
## stays fully opaque.
const PANEL_ALPHA := 0.9

const BODY_FONT := preload("res://assets/fonts/KianaClean12.ttf")
const TITLE_FONT := preload("res://assets/fonts/KianaRound16.ttf")
const BODY_SIZE := 12
const TITLE_SIZE := 16
## Line height of body text (glyphs are 12 px with descenders; 2 px of air).
const LINE_H := 14

const PANEL_TEX := preload("res://assets/ui/min/panel.png")
const RAISED_TEX := preload("res://assets/ui/min/panel_raised.png")
const SELECTED_TEX := preload("res://assets/ui/min/button_selected.png")


## A 9-slice box from one of the 6x6 frames (2 px corners).
static func box(tex: Texture2D, margin_h := 8.0, margin_v := 6.0, alpha := 1.0) -> StyleBoxTexture:
	var s := StyleBoxTexture.new()
	s.texture = tex
	s.texture_margin_left = 2
	s.texture_margin_top = 2
	s.texture_margin_right = 2
	s.texture_margin_bottom = 2
	s.content_margin_left = margin_h
	s.content_margin_right = margin_h
	s.content_margin_top = margin_v
	s.content_margin_bottom = margin_v
	s.modulate_color = Color(1, 1, 1, alpha)
	return s


static func panel_box(margin_h := 8.0, margin_v := 6.0) -> StyleBoxTexture:
	return box(PANEL_TEX, margin_h, margin_v, PANEL_ALPHA)


static func raised_box(margin_h := 3.0, margin_v := 2.0) -> StyleBoxTexture:
	return box(RAISED_TEX, margin_h, margin_v)


## Screen title ("Paused", "Overworld", a shop's name).
static func title(text: String, color := GOLD) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_override(&"font", TITLE_FONT)
	l.add_theme_font_size_override(&"font_size", TITLE_SIZE)
	l.add_theme_color_override(&"font_color", color)
	return l


static func label(text: String, color := CREAM) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_color_override(&"font_color", color)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


## 1 px horizontal divider.
static func divider() -> ColorRect:
	var r := ColorRect.new()
	r.color = LINE
	r.custom_minimum_size = Vector2(0, 1)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r


## Draws body text with the theme's 1 px ink shadow (for _draw() code).
static func draw_text(ci: CanvasItem, pos: Vector2, text: String, color := CREAM, size := BODY_SIZE,
		font: Font = BODY_FONT) -> void:
	ci.draw_string(font, pos + Vector2(0, 1), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, INK)
	ci.draw_string(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)


## Flat frame like the 9-slice art, drawn in code (1 px border, cut corners).
static func draw_frame(ci: CanvasItem, r: Rect2, fill: Color, line: Color) -> void:
	r = Rect2(r.position.round(), r.size.round())
	ci.draw_rect(r.grow(-1), fill)
	ci.draw_rect(Rect2(r.position + Vector2(1, 0), Vector2(r.size.x - 2, 1)), line)
	ci.draw_rect(Rect2(r.position + Vector2(1, r.size.y - 1), Vector2(r.size.x - 2, 1)), line)
	ci.draw_rect(Rect2(r.position + Vector2(0, 1), Vector2(1, r.size.y - 2)), line)
	ci.draw_rect(Rect2(r.position + Vector2(r.size.x - 1, 1), Vector2(1, r.size.y - 2)), line)
