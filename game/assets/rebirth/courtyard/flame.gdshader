shader_type canvas_item;
render_mode unshaded;

uniform float phase;
uniform int layer;

void fragment() {
	vec2 size = vec2(32., 40.);
	vec2 p = floor(UV * size);
	float tick = floor(TIME * 12.) + phase;
	float heat = sin(tick * .58) + .4 * cos(tick * 1.4);
	if (layer == 0) {
		// Move only the loose upper plume. The base stays seated in the coals.
		float rise = smoothstep(0., 22., 37. - p.y);
		vec2 sway = vec2(2.4 * sin(tick * .65 + p.y * .24), 2.5 + 1.9 * heat);
		vec2 source = p + round(sway * rise);
		COLOR = texture(TEXTURE, (source + .5) / size);
		if (source.y >= size.y || source.x < 0. || source.x >= size.x) {
			COLOR = vec4(0.);
		}
	} else if (layer == 1) {
		COLOR = vec4(0.);
		for (int i = 0; i < 3; i++) {
			float life = mod(tick + float(i) * 7., 22.) / 22.;
			float drift = 5. * sin(tick * .31 + float(i)) + 6. * float(i - 1);
			vec2 spark = floor(vec2(16. + drift, 32. - life * 31.));
			if (all(equal(p, spark))) {
				COLOR = vec4(1., .86 - life * .32, .2, 1. - life * .78);
			}
		}
	} else {
		// Warm pulse is confined to the source plume, never the metal rim.
		COLOR = vec4(1., .83, .23, COLOR.a * (.13 + heat * .085));
	}
}