// Hit flash: mixes a sprite's pixels toward flash_color, keeping its alpha.
// Used by VFX.flash(node). Safe on Sprite2D and AnimatedSprite2D.
shader_type canvas_item;

uniform vec4 flash_color : source_color = vec4(1.0);
uniform float flash_amount : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	COLOR = vec4(mix(c.rgb, flash_color.rgb, flash_amount), c.a);
}
