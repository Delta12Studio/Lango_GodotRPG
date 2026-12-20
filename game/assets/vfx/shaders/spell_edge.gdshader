shader_type canvas_item;

// Authored clouds and fire sometimes extend to the edge of the preview canvas.
// Feather that boundary and any nearer wall, preserving the sheet's own alpha.
uniform vec2 feet;
uniform float edge = 480.0;
uniform float start_x = 0.0;
uniform bool clouds = false;
uniform vec4 bounds = vec4(-100000.0, -100000.0, 100000.0, 100000.0);
varying vec2 frame_pixel;
varying vec2 world;

void vertex() {
	frame_pixel = VERTEX + feet;
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	vec2 distance_to_edge = min(frame_pixel - vec2(start_x, 0.0), vec2(edge, 270.0) - frame_pixel);
	COLOR.a *= smoothstep(0.0, 30.0, min(distance_to_edge.x, distance_to_edge.y));
	vec2 room = min(world - bounds.xy, bounds.zw - world);
	COLOR.a *= smoothstep(0.0, 8.0, min(room.x, room.y));
	if (clouds) {
		COLOR.a *= 1.0 - smoothstep(0.79, 1.08, length(frame_pixel / vec2(240.0, 135.0) - 1.0));
	}
}
