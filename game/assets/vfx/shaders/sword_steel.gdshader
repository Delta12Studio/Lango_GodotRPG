shader_type canvas_item;

// Use the actual registered slash pixels, including the original falloff.
// Split the spin at its equator to put the rear arc behind the player.
uniform float depth = 0.0;
uniform float strength = 1.0;
varying float local_y;

void vertex() {
	local_y = VERTEX.y;
}

void fragment() {
	if ((depth < 0.0 && local_y >= 0.0) || (depth > 0.0 && local_y < 0.0)) {
		discard;
	}
	float light = dot(COLOR.rgb, vec3(0.35, 0.45, 0.20));
	vec3 steel = mix(vec3(0.32, 0.43, 0.56), vec3(0.79, 0.89, 0.96), step(0.52, light));
	steel = mix(steel, vec3(1.0, 0.99, 0.91), step(0.87, light));
	COLOR = vec4(steel, COLOR.a * mix(strength, 1.0, step(0.87, light)));
}
