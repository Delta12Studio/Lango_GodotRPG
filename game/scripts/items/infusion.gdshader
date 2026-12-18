shader_type canvas_item;

uniform vec4 element : source_color;

// Keep the sheet's pixel edges, transparent frames and dark outlines intact.
void fragment() {
	float peak = max(COLOR.r, max(COLOR.g, COLOR.b));
	vec3 glow = mix(element.rgb, vec3(1.0), step(0.94, peak) * 0.45);
	COLOR.rgb = mix(COLOR.rgb, glow * (0.50 + 0.65 * peak), step(0.28, peak));
}
