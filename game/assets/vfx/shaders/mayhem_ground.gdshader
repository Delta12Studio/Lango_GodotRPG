shader_type canvas_item;
// Arena ground patch: 16 px terrain tiles pinned to the world grid, cut to a ragged
// ellipse on whole pixels. Neighbouring patches of one kind line up, and their rims sit
// a layer lower, so overlapping pools read as a single pool. Always fully opaque.
uniform sampler2D tiles : filter_nearest;
uniform float tile = 0.0;
uniform float radius = 32.0;
uniform float squash = 0.7;
uniform float flow = 0.0;
uniform vec2 centre;
uniform vec2 sand_min = vec2(-100000.0);
uniform vec2 sand_max = vec2(100000.0);
uniform bool rim = false;
uniform bool charged = false;
uniform bool steam = false;
uniform vec4 rim_color : source_color = vec4(0.05, 0.05, 0.13, 1.0);
varying vec2 world;

void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}

bool inside(vec2 p) {
	vec2 d = (p - centre) / vec2(1.0, squash);
	float edge = sin(p.x * 0.43 + p.y * 0.19) + sin(p.y * 0.57 - p.x * 0.23) + sin(p.x * 0.11);
	return length(d) + edge * 1.1 < radius;
}

void fragment() {
	vec2 p = floor(world);
	if (any(lessThan(p, sand_min)) || any(greaterThanEqual(p, sand_max))) {
		discard;
	}
	if (steam) {
		// Moving wisps and an unbroken rim mark the damaging vapour.
		vec2 d = (p - centre) / vec2(1.0, squash);
		if (!inside(p)) {
			discard;
		}
		if (length(d) < radius - 4.0 && mod(p.y + floor(TIME * 10.0) + 2.0 * sin(p.x * 0.25), 12.0) > 1.8) {
			discard;
		}
		COLOR = rim_color;
	} else if (rim) {
		if (!(inside(p + vec2(1.0, 0.0)) || inside(p - vec2(1.0, 0.0)) || inside(p + vec2(0.0, 1.0)) || inside(p - vec2(0.0, 1.0)))) {
			discard;
		}
		COLOR = rim_color;
	} else {
		if (!inside(p)) {
			discard;
		}
		vec2 cell = mod(p + vec2(floor(TIME * flow), 0.0), 16.0);
		COLOR = texelFetch(tiles, ivec2(int(cell.x) + int(tile) * 16, int(cell.y)), 0);
		if (charged) {
			// A broken, flickering filament across each charged pool.
			COLOR.rgb *= vec3(0.65, 0.43, 0.9);
			float phase = floor(TIME * 9.0);
			float arc = sin(floor(p.x * 0.4) * 1.6 + phase) * 2.0 + sin(p.x * 0.2 + phase) * 3.0;
			if (mod(p.y + arc + phase * 4.0, 13.0) < 1.55) {
				COLOR = rim_color;
			}
		}
	}
}
