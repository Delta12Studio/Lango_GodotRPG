shader_type canvas_item;
// The atlas contains painted illumination. Keep its fire and lightning emissive
// through the outdoor night tint without adding one Light2D per particle.
render_mode unshaded;

// Authored clouds and fire sometimes extend to the edge of the preview canvas.
// Feather that boundary and any nearer wall, preserving the sheet's own alpha.
uniform vec2 feet;
uniform float edge = 480.0;
uniform float start_x = 0.0;
uniform bool clouds = false;
uniform bool storm = false;
instance uniform bool caster_side = false;
uniform float limits[48];
uniform bool mask_walls = false;
uniform vec2 origin;
uniform float span;
instance uniform bool airborne = false;
instance uniform float band = -1.0;
uniform vec4 bounds = vec4(-100000.0, -100000.0, 100000.0, 100000.0);
varying vec2 frame_pixel;
varying vec2 world;

void vertex() {
	frame_pixel = VERTEX + feet;
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

void fragment() {
	// A descending strike may rise above a wall. Keep its footprint on the floor.
	vec2 footprint = world;
	if (airborne) {
		footprint.y += max(0.0, feet.y - frame_pixel.y) * 0.52;
	}
	if (mask_walls) {
		vec2 delta = footprint - origin;
		float angle = atan(delta.y, delta.x + 0.0001);
		int ray = int(mod(round(angle * 48.0 / TAU) + 48.0, 48.0));
		COLOR.a *= 1.0 - smoothstep(limits[ray] - 4.0, limits[ray] + 1.0, length(delta));
	}
	if (band >= 0.0) {
		float section = (frame_pixel.x - feet.x) * 6.0 / span;
		float d = abs(section - band - 0.5);
		if (band > 0.0 || section > 0.5) {
			COLOR.a *= 1.0 - smoothstep(0.52, 1.14, d);
		}
	}
	vec2 distance_to_edge = min(frame_pixel - vec2(start_x, 0.0), vec2(edge, 270.0) - frame_pixel);
	COLOR.a *= smoothstep(0.0, 30.0, min(distance_to_edge.x, distance_to_edge.y));
	vec2 room = min(footprint - bounds.xy, bounds.zw - footprint);
	COLOR.a *= smoothstep(0.0, 8.0, min(room.x, room.y));
	if (storm) {
		// The caster rune shares the cloud sheet. Leave the cloud unbroken.
		float rune = (1.0 - smoothstep(128.0, 157.0, frame_pixel.x)) * smoothstep(98.0, 138.0, frame_pixel.y);
		COLOR.a *= caster_side ? rune : 1.0 - rune;
	}
	if (clouds) {
		COLOR.a *= 1.0 - smoothstep(0.79, 1.08, length(frame_pixel / vec2(240.0, 135.0) - 1.0));
	}
}
