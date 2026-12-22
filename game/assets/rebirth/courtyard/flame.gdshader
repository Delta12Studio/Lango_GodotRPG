shader_type canvas_item;

uniform vec2 hearth;
uniform float phase;

void fragment() {
	vec2 p = UV / TEXTURE_PIXEL_SIZE - hearth;
	float t = floor(TIME * 10.0) + phase;
	float heat = sin(t * 0.58) + 0.4 * cos(t * 1.4);
	if (abs(p.x) < 15.0 && p.y < 2.0 && p.y > -39.0) {
		float reach = smoothstep(0.0, 25.0, -p.y);
		vec2 flicker = vec2(2.0 * sin(t + p.y * 0.18), 2.0 * heat);
		COLOR = texture(TEXTURE, UV + round(flicker * reach) * TEXTURE_PIXEL_SIZE);
	}
	float light = 1.0 - smoothstep(4.0, 25.0, length(p));
	COLOR.rgb += vec3(1.0, 0.54, 0.11) * light * (0.12 + 0.07 * heat);
}
