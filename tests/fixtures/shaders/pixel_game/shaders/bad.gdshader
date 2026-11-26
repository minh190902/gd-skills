// bad.gdshader: one of each problem. uniform sampler2D commented : filter_linear; is ignored.
shader_type canvas_item;
uniform sampler2D palette_tex;
uniform sampler2D detail : filter_linear_mipmap;
uniform sampler2D noise;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.rgb == vec3(1.0)) { c.a = 0.0; }
	/* COLOR = vec4(0.1, 0.9, 0.2, 1.0); in a block comment */
	if (distance(c.rgb, vec3(0.2, 0.8, 0.2)) < 0.01) { discard; }
	COLOR = vec4(0.5, 0.5, 0.5, 1.0);
	COLOR = mix(c, texture(detail, UV), 0.5);
}
