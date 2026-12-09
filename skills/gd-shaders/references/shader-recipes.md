# Shader recipes

Sketches in Godot 4 shading language (`canvas_item`); the ideas carry to GLSL, HLSL and Shader Graph (engine notes at the end). Each one says which style it suits. Keep one remap path per game: if the project already has a LUT shader, extend it instead of adding a parallel one.

Conventions used below:
- `lut` is a palette lookup texture: row 0 = base palette, row k = variant k, same column order. Width = palette size (≤ 256 here).
- Colors are compared with a small distance (`EPS ≈ 0.004`, about 1/255), never with `==`.

## 1. Palette remap by LUT row (pixel, palette-locked)

The base of every color variant: faction colors, darker band, night, poisoned.

```glsl
shader_type canvas_item;
uniform sampler2D lut : filter_nearest;   // nearest: never blend two entries
uniform int n_pal = 32;
uniform int row = 0;                      // 0 = unchanged

int find_index(vec3 c) {                  // nearest palette entry; replace with an index map if many sprites use it
	int best = 0; float bd = 1e9;
	for (int i = 0; i < 256; i++) {
		if (i >= n_pal) break;
		vec3 d = c - texelFetch(lut, ivec2(i, 0), 0).rgb;
		float e = dot(d, d);
		if (e < bd) { bd = e; best = i; }
	}
	return best;
}

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a > 0.5 && row != 0) {
		c.rgb = texelFetch(lut, ivec2(find_index(c.rgb), row), 0).rgb;
	}
	COLOR = c;                            // not c * COLOR: modulate would leave the palette
}
```
- Faster: bake the index into the red channel of the sprite (index / 255) and read `int(round(c.r * 255.0))`, one fetch instead of a loop.
- Recolor only one region: put the region's shades in their own columns and make the other rows equal to row 0 there.
- Free-palette pixel art can use a `uniform vec3` tint instead, but quantize the result (`floor(c * levels) / levels`) so it keeps a small set of shades.

## 2. Unit states: hit flash, acted grey, selected (any 2D style)

```glsl
uniform bool flash = false;               // 1–2 frames when hit
uniform int state_row = 0;                // LUT row: 0 normal, 1 acted (grey), 2 disabled
...
if (c.a > 0.5) {
	if (flash) c.rgb = texelFetch(lut, ivec2(white_index, 0), 0).rgb;      // the palette's lightest color
	else if (state_row != 0) c.rgb = texelFetch(lut, ivec2(find_index(c.rgb), state_row), 0).rgb;
}
```
- Drive these from game code through uniforms, not through `modulate`: modulate multiplies after the shader.
- Pair each state with a non-color cue (outline, icon, pose); see `gd-ux-audit`.

## 3. Outline from neighbors (pixel and cel)

```glsl
uniform vec4 outline_color : source_color;   // pick a palette entry
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a < 0.5) {
		vec2 px = TEXTURE_PIXEL_SIZE;
		float n = texture(TEXTURE, UV + vec2(px.x, 0)).a + texture(TEXTURE, UV - vec2(px.x, 0)).a
		        + texture(TEXTURE, UV + vec2(0, px.y)).a + texture(TEXTURE, UV - vec2(0, px.y)).a;
		if (n > 0.5) c = outline_color;
	}
	COLOR = c;
}
```
- The sprite needs one pixel of transparent margin on each side, or the outline is cut off.
- Four neighbors give a clean pixel outline; eight neighbors fill the corners (heavier look).

## 4. Dissolve with an ordered dither (pixel); with noise (smooth)

```glsl
uniform float amount : hint_range(0.0, 1.0) = 0.0;
float bayer4(ivec2 p) {
	int m[16] = int[](0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5);
	return (float(m[(p.y & 3) * 4 + (p.x & 3)]) + 0.5) / 16.0;
}
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	ivec2 p = ivec2(floor(UV / TEXTURE_PIXEL_SIZE));   // the art's pixel grid, not the screen's
	if (bayer4(p) < amount) discard;
	COLOR = c;
}
```
- Step `amount` in a few fixed values (0, .25, .5, .75, 1) per frame for a retro read.
- Smooth styles: replace the Bayer value with a noise texture and add a thin glowing edge where `noise - amount` is small.

## 5. Time of day and weather as LUT rows (palette-locked)

Make one LUT row per time (dawn, day, dusk, night) and per weather if needed, and pick the row in the remap shader of the scene (recipe 1, applied to the whole board or screen). The light change stays inside the palette, so the image check passes. A free-palette game can grade with `mix` toward a tint color, then quantize.

Keep marked UI colors (cursor, move range, selection) out of the grade: skip pixels within `EPS` of them, or draw the UI on a layer above the graded one.

## 6. Speaker dimming and flashback (portraits, any style)

- Not speaking: LUT row "dim" (two shades darker) for palette-locked art; `c.rgb *= 0.6` is fine for painted art.
- Flashback or memory: LUT row in the setting's sepia or desaturated shades. Use the same row for every image in the scene so the moment reads as one.

## 7. Wind sway stepped on the pixel grid (pixel)

```glsl
uniform float t = 0.0;                    // seconds, fed from the game
uniform float strength = 1.0;             // in art pixels
void vertex() {
	float k = 1.0 - UV.y;                 // top moves, base stays
	VERTEX.x += round(sin(t * 2.0 + VERTEX.y * 0.05) * strength * k);   // whole art pixels only
}
```
- `round` keeps the sprite on the grid; without it the pixels shimmer.
- For large hero trees where the trunk must stay immobile and a continuous loop reads as jitter, use clump-masked wind gusts (1-px steps, 0.72 s gust + 4.8 s rest, darker back canopy): [references/living-map.md](living-map.md#1-wind-gusts-on-trees-by-clumps-pixel-palette-locked).

## 8. Water shimmer on the pixel grid (pixel)

Pick the water shades as keys, and once in a while swap one pixel to the palette's highlight. Hash the art-pixel position plus a time step so the highlight moves one art pixel at a time:

```glsl
float h12(vec2 p) { vec3 q = fract(vec3(p.xyx) * 0.1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
...
if (distance(c.rgb, water) < EPS && h12(vec2(floor(p.x - floor(t * 3.0)), p.y)) > 0.95) c.rgb = highlight;  // highlight = a palette entry
```
- For world-map rivers, ponds, and coasts that need depth tiers, directional banks, damp rims, flow streaks, and dimmed night glints inside a locked palette, drive water from one quantized RGB mask: [references/living-map.md](living-map.md#2-layered-water-driven-by-a-baked-mask-pixel-palette-locked).

## 9. Paper map under candlelight (overview zoom)

At a far strategic zoom, keep the map as a physical paper sheet on a lit desk rather than a shrunken satellite view: replace close-zoom particles and multi-pass bloom with brushed ink-wash zones, ink-dot regional weather, hand-drawn march arrows, label-safe seal stamps, and a single-pass candlelight pool with crisp 2×2 settlement lamp dots: [references/living-map.md](living-map.md#3-paper-map-under-candlelight-overview-zoom).

## 3D games: the same ideas on surfaces

Most recipes above are 2D `canvas_item` / sprite shaders, but each has a 3D counterpart:
- **Palette lock / color grade**: remap the lit color in a full-screen post-process (read the screen, find the nearest palette entry or use a 3D LUT texture sampled nearest), or quantize light into bands per material. A per-material remap misses fog, particles and UI.
- **Toon / cel bands**: in the light function, `step` or a ramp texture sampled nearest on `dot(NORMAL, LIGHT)`; in Godot `spatial` shaders write `DIFFUSE_LIGHT` in `light()`, in Unity URP a custom lighting node or Shader Graph with a ramp. Same rule as 2D: a fixed number of bands, no `smoothstep` across an edge.
- **Unit states** (hit flash, disabled grey): set `ALBEDO` / Base Color from a uniform per instance (Godot `instance uniform`, Unity MaterialPropertyBlock), so one material serves every unit.
- **Outline**: inverted hull (a second pass pushing vertices out along normals, front faces culled) or an edge-detect post-process on depth and normals.
- **Dissolve**: `ALPHA_SCISSOR_THRESHOLD` / alpha clip against noise or a dither pattern; for a pixel look use screen-space Bayer.
- **Pixel-art 3D**: render to a low-resolution viewport with nearest upscale at an integer factor, and snap the camera to the texel grid so edges do not shimmer.
`shader_audit.py` reads `spatial` shaders and `.shader`/`.hlsl` files with the same checks; the rendered `--images` check works the same.

## Engine notes

**Godot 4**
- Pixel art: Project Settings → Rendering → Textures → Canvas Textures → Default Texture Filter = Nearest; stretch mode `canvas_items` or `viewport` with integer scale. A viewport or node can override it (`texture_filter`), which is why the audit lists where nearest is set in code.
- Sampler hints: `filter_nearest`, `filter_linear`, `_mipmap` variants, `repeat_enable`, `source_color` for color textures (sRGB). `hint_screen_texture` reads what was drawn below.
- `texelFetch(tex, ivec2, 0)` reads an exact texel with no filtering: the right call for LUTs.
- `COLOR` in `fragment()` already holds modulate times vertex color on entry; writing `c * COLOR` keeps the modulate.

**Unity**
- Texture import: Filter Mode = Point, Compression = None, Generate Mip Maps off for sprites at 1:1. Pixel Perfect Camera for integer scaling.
- Shader Graph: Sample Texture 2D with a Sampler State node set to Point; a LUT read uses the Point sampler and a UV at the texel center: `(index + 0.5) / width`.
- Sprite Renderer color multiplies like Godot's modulate.

**Web (Canvas, WebGL)**
- CSS `image-rendering: pixelated` on the canvas; `ctx.imageSmoothingEnabled = false` for 2D canvas.
- WebGL: `gl.NEAREST` for `TEXTURE_MIN_FILTER` and `TEXTURE_MAG_FILTER`; LUT texels at `(index + 0.5) / width`.
- Premultiplied alpha blends edge colors; for palette-locked art keep alpha at 0 or 1.
