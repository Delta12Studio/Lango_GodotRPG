instance uniform bool raised = false;
uniform vec2 origin;
uniform float limits[48];
uniform vec4 bounds;
uniform vec2 extent;
varying vec2 world;
void vertex() {
	world = (MODEL_MATRIX * vec4(VERTEX, 0.0, 1.0)).xy;
}
void fragment() {
	vec2 ground = world;
	// Upright flames and crests can rise over the back wall. Only their
	// footprint and illumination must end exactly at the arena's floor.
	if (raised && extent.x > 512.0) {
		ground.y += min(56.0, max(0.0, origin.y - world.y) * 0.38);
	}
	vec2 d = ground - origin;
	float angle = mod(atan(d.y, d.x + 0.0001) * 48.0 / TAU + 48.0, 48.0);
	int ray = int(floor(angle));
	float len = length(d);
	// Interpolate visibility, not wall distance. Preserve hard contact at walls
	// while softening the silhouette cast by a narrow post.
	float width = max(3.0, len * 0.07);
	float a = smoothstep(-1.0, width, limits[ray] - len);
	float b = smoothstep(-1.0, width, limits[(ray + 1) % 48] - len);
	COLOR.a *= mix(a, b, fract(angle));
	float edge = extent.x - length(d / vec2(1.0, extent.y));
	vec2 room = min(ground - bounds.xy, bounds.zw - ground);
	COLOR.a *= smoothstep(-0.5, 2.0, min(edge, min(room.x, room.y)));
}
