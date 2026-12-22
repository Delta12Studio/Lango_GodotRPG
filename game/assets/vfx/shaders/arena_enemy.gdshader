// Reconstruct each sprite texel as four display pixels. At a diagonal corner
// borrow the shared neighbour colour. Preserve one-pixel strokes, highlights
// and interior colours. No interpolation or new colours.
shader_type canvas_item;

varying vec4 tint;

void vertex() {
	tint = COLOR;
}

vec4 opaque_pixel(vec4 p) {
	return p.a == 0.0 ? vec4(0.0) : p;
}

void fragment() {
	vec2 quadrant = step(vec2(0.5), fract(UV / TEXTURE_PIXEL_SIZE)) * 2.0 - 1.0;
	vec2 dx = vec2(quadrant.x * TEXTURE_PIXEL_SIZE.x, 0.0);
	vec2 dy = vec2(0.0, quadrant.y * TEXTURE_PIXEL_SIZE.y);
	vec4 side = opaque_pixel(texture(TEXTURE, UV + dx));
	vec4 up = opaque_pixel(texture(TEXTURE, UV + dy));
	if (side == up && side != opaque_pixel(texture(TEXTURE, UV - dx)) && up != opaque_pixel(texture(TEXTURE, UV - dy))) {
		COLOR = side * tint;
	}
}
