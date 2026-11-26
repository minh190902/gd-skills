// good.gdshader: remaps through the LUT, compares with a distance, writes palette colors only.
shader_type canvas_item;
uniform sampler2D lut : filter_nearest;
uniform int row = 0;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (distance(c.rgb, vec3(51.0, 102.0, 153.0) / 255.0) < 0.004) {
		c.rgb = texelFetch(lut, ivec2(3, row), 0).rgb;
	}
	if (c.a > 0.5 && row == 2) { c.rgb = vec3(1.0); }
	COLOR = c;
}
