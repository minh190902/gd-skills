# Living-map shader recipes (pixel art, Godot 4)

Three runtime recipes for 2D pixel-art world and region maps that keep the pixel grid and locked palette intact across zoom levels:

1. **Wind gusts on trees by clumps** — discrete 1-pixel wave sway across canopy clumps with long rests, immobile trunks, and a back canopy to seal seams.
2. **Layered water driven by a baked mask** — depth tiers, directional shore edges, damp banks, flow-aligned streaks, and hour-based night dimming from one quantized RGB mask.
3. **Paper map under candlelight (overview zoom)** — a dedicated far-zoom surface where the map reads as physical paper on a desk, with ink-wash territory zones, ink-dot weather, hand-drawn arrows, seal stamps, and single-pass candlelight without bloom.

All sketches use Godot 4 `canvas_item` shading language with `filter_nearest` and integer art-pixel coordinates. Colors come from config uniforms verified against the game's locked palette (never hard-coded off-palette literals, never `==` on colors). Source art creation, contact shadows, and comparison sheets belong to `gd-pixel-art`.

---

## 1. Wind gusts on trees by clumps (pixel, palette-locked)

**Short form (grass, banners, small props):** offset `VERTEX.x` by `round(sin(t * 2.0 + VERTEX.y * 0.05) * strength * (1.0 - UV.y))` so movement snaps to whole art pixels. That breaks down on large trees: the whole silhouette wobbles as one slab, or the trunk bends away from its roots. For large hero trees, segment the canopy into real leaf tufts, group whole tufts with a baked mask, and shift groups in discrete wind gusts.

### When to use / when not
- **Use for:** landmark or hero trees (and similar multi-tuft foliage, ~18–32+ art px wide) viewed at close zoom levels on a pixel-art map, where calm readability matters between gusts.
- **Do not use for:** dense background forest tiles on a world map (keep ordinary world-map forests static so the map stays calm), far or medium zoom levels (1-px shifts shimmer when shrunk), winter bare-branch/snow variants, or sprites without a clear trunk/canopy split.

### Asset prep and mask channel contract
Bake three aligned textures per tree kind (plus an optional static winter texture), all **padded by 1 art px of transparent margin on every side** so a 1-px group shift never clips at the texture border (shift the sprite's draw offset by `-1` px on each axis; place any ground contact shadow on a flat ground layer beneath the tree).

1. **Base sprite (`TEXTURE`):** full tree (canopy, trunk, roots), locked to the game's palette.
2. **Back canopy (`back_tex`):** trunk copied pixel-for-pixel plus a solid dark canopy fill (the darkest step of the foliage ramp). **Erode the outer canopy edge in all 8 directions** (3×3 kernel, not only windward and top edges) so no back-layer pixel shows on bright outer rims when tufts shift, while interior crevices between tufts stay sealed. Sweep all gust states (including horizontal flip if used) to patch any enclosed interior canopy hole (`0` holes) and trim any remaining back pixel that exposes along the outer silhouette.
3. **Clump mask (`clump_mask`, RGBA8, `filter_nearest`):** segment **real leaf tufts first**, then group whole tufts into **3–5 sway groups** along the wind direction. **Do not use Voronoi or geometric distance growth around 4–5 lobe centers — it slices straight across real leaf tufts** (over 40 % of tufts cut in testing).
   - **Step A — Segment real leaf tufts:** separate canopy foliage above the dark-crevice lightness floor (e.g. Lab `L* > 24`). Inside each foliage mass, seed bright crowns by lowering the lightness threshold step by step with mass size (e.g. `L* > 48` first for very large masses `≥ 420 px`, then `41`, then `35` for masses `≥ 120 px`, keeping cores `≥ 12 px` until at least 2 seeds appear). Grow regions from those seeds with **Dijkstra where darker pixels cost more** (e.g. step cost `1 + 4 · clamp((L_hi − L) / (L_hi − L_lo), 0, 1)²` on 4-neighbors), so borders settle into dark crevices rather than straight cuts. Assign deep-shadow pixels (`L* ≤ 24`) to the nearest adjacent tuft (bounded BFS up to ~8 steps, keeping standalone deep-shadow patches `≥ 12 px` as their own shadow tuft, then nearest-tuft snap for any remaining crevice pixels). Merge every tuft under **`~12 px`** into the neighbor sharing the longest edge (or nearest tuft if isolated).
   - **Step B — Group whole tufts into 3–5 sway groups (never split a tuft):** treat each tuft as indivisible so every pixel of a tuft gets the same `(group_id, band, motion)`. Seed groups along the wind axis by area quantiles, then refine on the **tuft adjacency graph**: penalize group borders crossing bright-bright adjacent pixel pairs (e.g. both pixels `L* > 28`), balance group area, and require **every group to keep at least one outer/rim tuft**. Order the final 3–5 groups along the wind direction. Targets: **`0` tufts cut** and **`≥ 95 %` of group-border length on dark crevices** (`min(L1, L2) ≤ 28`).
   - **Lock wood:** assign **all wood pixels and dark outline pixels touching wood** to `clump_id = 0`.

| Channel | Encoded values (0–255) | Meaning |
|---|---|---|
| **R** (group ID) | `0` = trunk & roots (immobile); `40..200` = `group_id * 40` (groups 1..5; up to `240` for 6) | Which whole-tuft sway group owns the pixel (`A == 0` is transparent) |
| **G** (wave band) | `0, 51, 102, 153, 204` (`band * 51`, `band = group_id - 1`) | Phase delay band ordered along the wind direction |
| **B** (motion) | `0` = static (trunk/roots); `64` = core tuft near trunk/center — sways horizontally at normal strength and stays still at light strength (*trial note*: lets one mask serve two strengths; not yet owner-approved in game); `128` = outer rim tuft (horizontal shift only); `255` = upper/crown rim tuft (horizontal shift + 1-px upward lift at mid-gust) | Motion tier and vertical lift permission |
| **A** | `255` on opaque sprite pixels, `0` outside | Occupancy |

### Shader sketch (Godot 4 `canvas_item`)
```glsl
shader_type canvas_item;

uniform sampler2D back_tex : filter_nearest;
uniform sampler2D clump_mask : filter_nearest;
uniform int wind_mode = 1;           // 0 = still (far zoom / winter), 1 = normal gust, 2 = light gust (trial: outer rims only)
uniform float wind_time = 0.0;
uniform float tree_phase = 0.0;      // per-tree phase from world x, e.g. fmod(x / 160.0, 2.5)
uniform float step_sec = 0.16;       // 160 ms per step
uniform float band_lag_sec = 0.08;   // 80 ms lag between wave bands
uniform float gust_dur_sec = 0.72;   // 0.72 s active gust (< 1 s)
uniform float rest_sec = 4.8;        // 4.8 s calm; 2.4 s in rain/wind
uniform int clump_count = 5;
uniform ivec2 wind_dir = ivec2(1, 0);

// Optional season palette remap (runs after sampling so output stays palette-locked)
uniform bool use_season_lut = false;
uniform sampler2D season_lut : filter_nearest;
uniform int n_pal = 64;

int read_clump(vec4 m) { return (m.a < 0.5) ? -1 : int(floor(m.r * 255.0 / 40.0 + 0.5)); }
int read_band(vec4 m)  { return int(floor(m.g * 5.0 + 0.5)); }

ivec2 band_offset(int band, bool can_lift) {
	if (wind_mode == 0) return ivec2(0);
	float cyc = mod(wind_time - tree_phase, gust_dur_sec + rest_sec);
	float u = cyc - float(band) * band_lag_sec;
	if (u < 0.0 || u >= step_sec * 3.0) return ivec2(0);
	int st = int(floor(u / step_sec));
	if (st == 1 && can_lift) return wind_dir + ivec2(0, -1);
	return wind_dir;
}

void fragment() {
	ivec2 sz = textureSize(TEXTURE, 0);
	ivec2 p = clamp(ivec2(floor(UV * vec2(sz))), ivec2(0), sz - ivec2(1));
	vec4 out_col = vec4(0.0);

	if (wind_mode == 0) {
		out_col = texelFetch(TEXTURE, p, 0);
	} else {
		vec4 bk = texelFetch(back_tex, p, 0);
		if (bk.a > 0.5) out_col = bk;

		// Test the 3 discrete integer shifts: rest, horizontal push, push + lift
		ivec2 cands[3] = ivec2[3](ivec2(0), wind_dir, wind_dir + ivec2(0, -1));
		for (int i = 0; i < 3; i++) {
			ivec2 src = p - cands[i];
			if (src.x >= 0 && src.y >= 0 && src.x < sz.x && src.y < sz.y) {
				vec4 m = texelFetch(clump_mask, src, 0);
				int cid = read_clump(m);
				if (cid >= 1 && cid <= clump_count) {
					bool can_move = (wind_mode == 2) ? (m.b > 0.40) : (m.b > 0.18);
					ivec2 exp_d = can_move ? band_offset(read_band(m), m.b > 0.75) : ivec2(0);
					if (exp_d == cands[i]) {
						vec4 fc = texelFetch(TEXTURE, src, 0);
						if (fc.a > 0.5) out_col = fc;
					}
				}
			}
		}
		// Trunk and roots (clump_id == 0) never move
		if (read_clump(texelFetch(clump_mask, p, 0)) == 0) {
			vec4 tc = texelFetch(TEXTURE, p, 0);
			if (tc.a > 0.5) out_col = tc;
		}
	}
	// If use_season_lut is true, remap out_col.rgb via season_lut (shader-recipes.md recipe 1) here
	COLOR = out_col;
}
```

### Default numbers and why
- **1 whole art pixel per group** (`ivec2` shift via `texelFetch`): preserves the pixel grid; sub-pixel shifts blur, and 2-px shifts tear small canopies apart.
- **Gust `0.72 s` in `160 ms` even steps, `80 ms` band lag, then `4.8 s` stillness (`2.4 s` in rain/wind):** a slow continuous 1-px loop (e.g. 1.6 s cycle at 400 ms per step) reads as jitter/crawl on a static map. Fast, even steps under a second followed by stillness read as a breeze and keep the map calm to scan.
- **Per-tree phase from world `x`** (e.g. `fmod(x / 160.0, 2.5)`): gusts sweep naturally across the screen instead of every tree pulsing in unison.
- **Close zooms only (`wind_mode = 0` at medium/far zoom and winter):** prevents far-zoom shimmer and keeps bare winter branches still; when `wind_mode == 0`, output matches the base sprite pixel for pixel.

### Common mistakes
- **Partitioning with Voronoi or lobe centers:** slices across real leaf tufts so clusters tear mid-lobe during gusts; segment real tufts first and group whole tufts along dark crevices.
- **Eroding `back_tex` only on windward and top edges:** leaves dark 1-px back-layer pixels exposed on bright rims when outer tufts shift; erode all 8 directions instead.
- **Static duplicate left visible underneath:** if the animated tree replaces a static map prop, hide the static sprite whenever the swaying layer is active; otherwise static edges peek out by 1 px during gusts.
- **Missing 1-px transparent padding:** shifted canopy edges clip against the texture boundary.
- **Trunk outline not locked to `clump_id = 0`:** dark outline pixels touching wood shift with the canopy and detach from the trunk.
- **Missing foot shadow or bad placement:** newly added swaying trees still need a ground contact shadow (with a winter variant) and clear space away from nearby roofs and UI labels.
- **Duplicate `class_name`:** remove `class_name` from any prototype script left in a tools folder when promoting the layer script into the main scene folder.
- **Trial notes:**
  - Blue-channel level `64` for core tufts (`wind_mode = 2` light strength, where only outer/crown rims sway) lets one mask serve two strengths, but is a trial note until the owner approves it in game.
  - On a close, static scene, swaying whole forests by tile groups may be fine (ordinary world-map forests stayed static); this is a trial note, not a rule, until the owner has seen it in game.
  - Slow continuous sway (1.6 s loop) was rejected on a world map; only trial it in close-up foreground scenes where the camera is not static.

### How to check
1. **Mask & back-layer metrics (offline bake check):** measure **tufts cut = `0`** (every real leaf tuft stays inside one sway group) and **% of group border on dark crevices ≥ 95 %** (adjacent cross-group pairs with `min(L1, L2) ≤ 28`), plus `0` back-layer pixels exposed on bright outer rims and `0` new enclosed canopy holes across all gust states. An autumn canopy is sparser, so it needs its own mask, never the summer one.
2. **Multi-zoom & season stills:** capture at every zoom level (far, medium, close) and in winter, comparing rest vs peak-gust timestamps. At medium/far zoom and in winter, pixel diff must be **0 px**.
3. **Motion GIF:** record a real-time GIF at close zoom (e.g. 80 ms/frame across one full gust + rest cycle, ~5.5 s). Diff the trunk/root box across all frames (**`diff = 0 px`**) and confirm active motion lasts under 1 s followed by continuous stillness.
4. **Shader and palette audit:** run `python -I <skill_dir>/scripts/shader_audit.py <game_root> --strict` (0 filter/equality problems) and `--images` on the baked tree PNGs plus a clean runtime capture (free-color post-lighting/clouds off) → **0 off-palette pixels**.

---

## 2. Layered water driven by a baked mask (pixel, palette-locked)

**Short form (flat water tiles):** match key water colors with `distance(c.rgb, water) < 0.015`, hash the art-pixel position minus `floor(t * 3.0)`, and swap occasional pixels to a palette highlight. That leaves rivers and ponds flat, puts dark borders around every shore equally, and lets daytime sparkles glare at night. Drive depth, shore direction, damp rims, flow streaks, and night dimming from one offline-baked mask instead.

### When to use / when not
- **Use for:** pixel-art world or region maps with rivers, ponds, marshes, or coasts that need depth steps, shaded north banks, sunlit shallow rims, flow-aligned streaks, and dimmed night glints inside a locked palette.
- **Do not use for:** small repeating tile water where a 4-frame animated tile is simpler, painted/smooth water, or the far overview zoom (use the 1-px slow glint in Recipe 3 instead).

### Asset prep and mask channel contract
Bake one **1:1 art-pixel RGB8 mask** (`depth_mask`, `filter_nearest`, uncompressed) offline from the water layer or terrain generator. Quantize every channel into discrete steps (keeping ≤ 48 unique RGB values and running 4-neighbor orphan cleanup so strict pixel checks pass).

| Channel | Values (0–255) | Meaning |
|---|---|---|
| **R** (depth tier) | `0` = land; `51` = shoreline (`dist == 1` px); `102` = near-shore (`dist == 2`); `153` = mid (`dist 3..4`); `204` = deep (`dist 5..8`); `255` = very deep (`dist >= 9`, wide marsh core/sea) | Distance-from-land step (alternating 4/8-neighbor erosion or Euclidean distance transform) |
| **G** (shore kind) | `0` = interior water or dry land; `85` = dark north/upper bank 1-px shadow edge (water `dist == 1` with land at `y-1`, or steep cutbank); `170` = bright/open shallow 1-px edge (water `dist == 1` without land above); `255` = damp ground 1-px land rim adjacent to water (**natural sand/grass only**; exclude bridges, roads, walls, buildings, docks) | Directional bank and damp-rim flags |
| **B** (water kind) | `0` = land; `85` = narrow/medium river; `170` = wide river or lake/marsh; `255` = sea | Body class for depth tiering and flow behavior |

- **Sand-bar and terrain generator contract:** if a terrain or river-bar generator paints sand bars, mid-river islands, shallow rims, and damp banks, have it emit the exact same `G` channel (`85` dark north/cutbank shore, `170` bright shallow edge around bars and south banks, `255` natural damp rim excluding bridges/roads/settlements/docks) plus `R` and `B`. Swapping in a better terrain-baked mask then upgrades runtime water with zero shader changes.
- **Optional flow map (`flow_map`, `filter_nearest`, e.g. 1/8 map scale):** `RG` encodes unit downstream vector `(dir * 0.5 + 0.5)`; `B > 0.5` marks flowing rivers, `B == 0` marks still lakes, marshes, and seas.
- **Palette config:** keep all water and wet-sand RGB colors in a JSON config checked against the locked palette and push them as uniforms, never as unverified literals.

### Shader sketch (Godot 4 `canvas_item`)
```glsl
shader_type canvas_item;

uniform vec2 map_size = vec2(2048.0, 2048.0);
uniform float sim_time = 0.0;
uniform bool water_enabled = true;
uniform sampler2D depth_mask : filter_nearest;
uniform sampler2D flow_map : filter_nearest;

// Locked-palette colors supplied from config
uniform vec3 shallow_col;
uniform vec3 water_col;
uniform vec3 deep_col;
uniform vec3 very_deep_col;
uniform vec3 shore_orig_col;
uniform vec3 north_bank_col;
uniform vec3 glint_col;
uniform vec3 sparkle_col;
uniform vec3 trough_col;
uniform vec3 trough_deep_col;
uniform vec3 sand0_col;
uniform vec3 sand1_col;
uniform vec3 wet_sand_col;

// Restrained defaults ("level A")
uniform float shore_lap_fps = 2.0;
uniform float shore_lap_density = 0.28;
uniform float water_fps = 3.0;
uniform float streak_density = 0.14;
uniform int streak_min_len = 2;
uniform int streak_max_len = 3;
uniform float sparkle_ratio = 0.22;
uniform float still_density = 0.10;
uniform float trough_density = 0.08;
uniform float night_dim = 0.0;       // noon 0.0, dawn 0.15, dusk 0.35, twilight 0.72, night 1.0

varying vec2 at;

float h12(vec2 p) {
	vec3 q = fract(vec3(p.xyx) * 0.1031);
	q += dot(q, q.yzx + 33.33);
	return fract((q.x + q.y) * q.z);
}

void vertex() { at = VERTEX; }

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a > 0.5 && water_enabled) {
		vec2 p = floor(at);
		vec2 uv_m = clamp((p + vec2(0.5)) / map_size, vec2(0.0), vec2(1.0));
		// Run season LUT remap here first (and record bool in_snow)
		bool in_snow = false;

		vec3 dm = texture(depth_mask, uv_m).rgb;
		int d_tier = int(floor(dm.r * 5.0 + 0.5));
		int bank_kind = int(floor(dm.g * 3.0 + 0.5));
		int w_class = int(floor(dm.b * 3.0 + 0.5));

		// 1. Damp 1-px sand rim (natural sand only, never over snow/bridges)
		if (d_tier == 0 && bank_kind == 3 && !in_snow) {
			if (distance(c.rgb, sand0_col) < 0.015 || distance(c.rgb, sand1_col) < 0.015) {
				c.rgb = wet_sand_col;
			}
		}

		// 2. Gate strictly to pixels that are already water in the base art
		bool is_deep = distance(c.rgb, deep_col) < 0.015;
		bool is_water = distance(c.rgb, water_col) < 0.015 || is_deep
		             || (distance(c.rgb, shore_orig_col) < 0.015 && d_tier > 0);

		if (is_water && d_tier > 0) {
			vec3 out_c = is_deep ? deep_col : water_col;
			bool allow_streak = true;

			if (bank_kind == 1) {
				out_c = north_bank_col;                  // dark 1-px upper/north bank shadow
				allow_streak = false;
			} else if (bank_kind == 2) {
				out_c = water_col;                       // open shallow shore (no harsh dark rim)
				allow_streak = false;
			} else if (d_tier >= 5) {
				out_c = very_deep_col;
			} else if (d_tier == 4 || (d_tier == 3 && w_class >= 2)) {
				out_c = deep_col;
			}

			// Slow whole-pixel shore lap in 4-px shoreline segments
			if (bank_kind == 2 || d_tier == 2) {
				vec2 seg = floor(p * 0.25);
				if (h12(seg + vec2(3.1, 7.7)) < shore_lap_density) {
					float phase = mod(floor(sim_time * shore_lap_fps) + floor(h12(seg + vec2(11.3, 5.9)) * 4.0), 4.0);
					if (bank_kind == 2 && phase < 1.5) out_c = (night_dim < 0.75) ? shallow_col : water_col;
					else if (bank_kind == 2 && phase < 2.5) out_c = deep_col;
					else if (d_tier == 2 && phase >= 1.5 && phase < 2.5) {
						if (night_dim < 0.72) out_c = shallow_col;
						allow_streak = false;
					}
				}
			}

			// Flow-aligned 2-3 px river streaks or half-speed horizontal still-water ripples
			if (allow_streak) {
				vec3 fl = texture(flow_map, uv_m).rgb;
				float day_k = clamp(1.0 - night_dim * 0.74, 0.20, 1.0);
				float sp_ratio = (night_dim < 0.55) ? (sparkle_ratio * (1.0 - night_dim * 1.45)) : 0.0;
				bool is_night = night_dim >= 0.80;
				bool flowing = fl.b > 0.5;
				float step_t = floor(sim_time * (flowing ? water_fps : max(1.0, water_fps * 0.5)));
				vec2 dir = flowing ? normalize(fl.rg * 2.0 - 1.0 + vec2(0.0001, 0.0)) : vec2(1.0, 0.0);
				float along = floor(dot(p, dir)) - step_t;
				float across = floor(dot(p, vec2(-dir.y, dir.x)));
				float span = flowing ? 8.0 : 10.0;
				float cell = floor(along / span);
				float in_cell = along - cell * span;
				if (mod(across + mod(cell, 2.0), 2.0) < 0.5) {
					float cyc = floor((step_t + h12(vec2(cell, across)) * 16.0) / 10.0);
					float r = h12(vec2(cell + cyc * 13.0, across * 7.0 + 3.0));
					float slen = float(streak_min_len) + floor(h12(vec2(cell, across + 19.0)) * float(streak_max_len - streak_min_len + 1));
					float st = floor(h12(vec2(cell + 5.0, across + 11.0)) * max(1.0, span - slen));
					if (in_cell >= st && in_cell < st + slen) {
						float dens = (flowing ? streak_density : still_density) * day_k;
						if (r < dens) {
							bool head = in_cell >= (st + slen - 1.0);
							if (head && sp_ratio > 0.01 && r < dens * sp_ratio) out_c = sparkle_col;
							else if (is_night) out_c = (r < dens * 0.30) ? glint_col : water_col;
							else out_c = glint_col;
						} else if (r > 1.0 - trough_density) {
							out_c = (d_tier >= 4 || is_deep) ? trough_deep_col : trough_col;
						}
					}
				}
			}
			c.rgb = out_c;
		}
	}
	COLOR = c;
}
```

### Default numbers and why (restrained "level A")
- **Shore lap `2.0 Hz`, `density 0.28`:** sparse 4-px segments gently shift one pixel; faster or denser lapping draws the eye away from settlements and unit markers.
- **River streaks `3.0 fps`, `2–3 px` long, `density 0.14` (still water `1.5 fps`, `density 0.10`, dark troughs `0.08`):** low discrete frame rate reads as calm water rather than shimmer; short streaks show current direction without clutter.
- **Hour-based dimming (`night_dim`: noon `0.0`, dawn `0.15`, dusk `0.35`, twilight `0.72`, night `1.0`):** daytime bright sparkles (`sparkle_ratio = 0.22`) drop to `0.0` once `night_dim >= 0.55`, and full night (`>= 0.80`) keeps only sparse muted glints so water never glares in the dark.
- **Gentle depth progression (`very_deep` at `d_tier >= 5`, `deep` at `d_tier == 4` or wide `d_tier == 3`):** high-contrast shore borders and dark pools across small ponds competed with UI labels at medium zoom.

### Common mistakes
- **2-px river loses all animation (core-width trap):** a 2-px wide river with a 1-px shore line on *both* sides marks both pixels as `dist == 1` (`bank_kind` 1 or 2, where `allow_streak = false`), leaving **0 px of water core**, so flow animation vanishes. **Fix:** keep **≥ 2 px of interior water core** — widen narrow channels, or put the shore treatment on **one side only** (e.g. dark north bank only) so the remaining pixel(s) animate as core.
- **Missing base-art color gate:** driving water solely from `depth_mask.r > 0` animates water right over bridges, docks, or baked structures. Always check `distance(c.rgb, water_key) < 0.015` first.
- **Zoom/season switch clobbering the material:** returning from an overview zoom that calls `set_season()` can reset the close-zoom ground material back to a plain season shader, silently disabling water. Re-sync the water material (`sync_near_material()`) after zoom and season updates.
- **Damp rim staining bridges or snow:** mask out bridges, roads, buildings, and docks when baking `G = 255`, and guard damp-sand recoloring with `!in_snow`.
- **Bright daytime sparkles left on at night:** always push `night_dim` whenever the lighting hour changes.
- **Trial notes:** baking `depth_mask` purely from flat water colors cannot produce 3 depth tiers inside tiny ponds; baking directly from terrain bathymetry improves them automatically under the same channel contract (not yet verified by eye). A louder "level B" variant (deeper cores on small ponds, wet grass along banks, shore foam, 2–4 px streaks) and a hybrid "level B depth + level A shores" were proposed in reports but not chosen over level A.

### How to check
1. **Multi-zoom & time-of-day stills:** capture every close/medium zoom (e.g. ×2, ×3, ×5) at **noon and night**. Verify narrow rivers keep an animated core, bridges/docks stay untouched, and bright water pixels drop sharply at night (0 daytime sparkles).
2. **Motion GIF:** record a real-time GIF at close zoom (×5 noon) to verify shore lapping and downstream streaks move smoothly without flicker.
3. **Zoom-transition check:** toggle overview zoom → close zoom and confirm the water shader stays bound (and overview zoom stays unaffected, 0 changed pixels).
4. **Shader and palette audit:** run `shader_audit.py --strict` on the shader and `--images` on a clean runtime capture (with free-color lighting/clouds off) → **0 off-palette pixels** from water.

---

## 3. Paper map under candlelight (overview zoom)

At the far overview zoom, treat the map as a **physical parchment sheet resting on a lit desk**, never as a shrunken satellite photo. Replace close-zoom particles, heavy bloom, and busy surface detail with brushed ink washes, ink-dot regional weather, hand-drawn campaign marks, and a single-pass warm candle pool.

### When to use / when not
- **Use for:** a dedicated far/strategic overview zoom (`zoom == 0`) rendered from its own low-resolution map sheet (e.g. 1/8 scale), where territories, marches, weather regions, and time of day must read cleanly at a glance.
- **Do not use for:** close tactical or travel zooms — switch the overview stack **completely off** when zooming in, and restore close-zoom ground, lighting, and weather layers cleanly.

### Asset prep and layer stack
- **Overview sheet + season LUT:** small locked palette (e.g. 26 colors), `filter_nearest`, snapped to integer overview pixels (`floor(at)`).
- **Ink-mark sprite atlas (`filter_nearest`, palette-locked):** square/round **seal stamps** (e.g. `11×11` px), **4-frame coiled ink smoke** for burning sites, and **2-frame settlement flags** — check the atlas with `pixel_check.py --strict` (from `gd-pixel-art`) and `shader_audit.py --images`.
- **Three-layer runtime stack (active ONLY at overview zoom):**
  1. **Paper surface shader (`overview_paper`):** season LUT → slow 1-px river glint (`2.0 fps`) → domain-warped brush-grain **territory ink wash** (damped over water `0.32` and dark ink `0.55` so geography reads through) → 2-step **drifting cloud shadows** skipping a clear radius around settlements → faint regional weather paper tint.
  2. **Integer ink overlay (`Node2D`, `filter_nearest`, drawn *below* unit tokens and UI labels):**
     - **Hand-drawn march arrows:** dashed Catmull-Rom spline (`3 px` wide) with a 1-px paper-colored halo, travelling accent pulse, and inked arrowhead; length grows with campaign day.
     - **Seal stamps:** placed beside settlements after testing candidate offsets against each settlement's screen-space `Label` rect + margin so stamps **never cover labels**.
     - **Ink-dot regional weather (not particles):** deterministic integer-pixel ink marks inside the forecast ellipse, skipping a clear radius (`9–11` px) around settlements — rain (3–4 px slanted marks, 8 fps), snow (1×1 / 2×1 dots, 4 fps), dust (2×1 dashes, 8 fps), mist (4×1 horizontal wisps, 2 fps).
     - Small animated marks (2-frame flags at 2 fps, 4-frame coiled ink smoke at 3 fps) and crisp **2×2 golden/ember night lamp dots** at settlements.
  3. **Single-pass candlelight post-pass (`overview_candle`):** one `SubViewport` (`filter_nearest`, `snap_2d_transforms_to_pixel = true`, `texelFetch`) replacing close-zoom multi-pass bloom viewports (typically *faster* than close zoom). Warm candle pool with subtle stepped flicker fading to darkened parchment margins and a shadowed desk outside the map sheet, plus tight non-bloom settlement halos and un-darkened 2×2 lamp dots.

### Shader sketch (Godot 4 `canvas_item`)
**Part A — paper surface (`overview_paper`):**
```glsl
shader_type canvas_item;

uniform vec2 map_size = vec2(512.0, 512.0);
uniform float sim_time = 0.0;
uniform int zone_count = 0;
uniform vec4 zones[6];          // (cx, cy, radius_px, strength)
uniform vec4 zone_aspect[6];    // (ax, ay, 0, 0)
uniform float wash_alpha = 0.42;
uniform float wash_rim_alpha = 0.60;
uniform float wash_grain = 0.34;
uniform vec3 wash_fill_col;     // locked-palette vermilion/ink fill
uniform vec3 wash_rim_col;      // locked-palette deeper rim ink
uniform float cloud_coverage = 0.24;
uniform float cloud_rim_dark = 0.08;
uniform float cloud_core_dark = 0.14;
uniform float cloud_speed = 1.8;
uniform int city_count = 0;
uniform vec4 city_pos[16];      // (ov_x, ov_y, clear_radius, 0)

varying vec2 at;
// Include h12(), vnoise(), fbm2() and near_city(p) helpers as in living-map water/cloud shaders

void vertex() { at = VERTEX; }

void fragment() {
	vec4 c = texture(TEXTURE, UV);
	if (c.a > 0.5) {
		vec2 p = floor(at);
		vec3 col = c.rgb;
		// 0. Overview season LUT remap; 1. Rare 1-px river glint (2.0 fps, threshold 0.948)

		// 2. Domain-warped brush ink wash (stronger pigment rim, damped on water & dark ink)
		if (zone_count > 0) {
			float best_v = 0.0; float best_r = 0.0;
			vec2 pw = p + (vec2(fbm2(p * 0.048 + vec2(3.1, 7.9)), fbm2(p * 0.048 + vec2(19.4, 2.7))) - 0.5) * 15.0;
			for (int i = 0; i < 6; i++) {
				if (i >= zone_count) break;
				vec4 z = zones[i];
				if (z.z <= 1.0 || z.w <= 0.01) continue;
				float nd = length((pw - z.xy) / max(zone_aspect[i].xy, vec2(0.25))) / z.z;
				if (nd < 1.12) {
					best_v = max(best_v, (nd < 0.96) ? (0.48 + 0.52 * clamp(1.0 - nd, 0.0, 1.0)) * z.w : 0.0);
					best_r = max(best_r, (nd >= 0.78 && nd <= 1.02) ? (1.0 - abs(nd - 0.90) / 0.14) * z.w : 0.0);
				}
			}
			if (best_v > 0.01 || best_r > 0.01) {
				float stroke = vnoise(vec2(p.x * 0.12 + p.y * 0.05, p.y * 0.34));
				float dot_n = h12(p);
				float bristle = (1.0 - wash_grain) + wash_grain * (stroke * 0.72 + dot_n * 0.28);
				float damp = (dot(col, vec3(0.299, 0.587, 0.114)) < 0.24 ? 0.55 : 1.0); // also * 0.32 on water
				float af = clamp(best_v * wash_alpha * bristle * damp, 0.0, 0.62);
				float ar = clamp(best_r * wash_rim_alpha * (0.65 + 0.35 * stroke) * damp, 0.0, 0.68);
				if (best_r > 0.10 && dot_n < 0.26) ar *= 0.25;
				col = col * (1.0 - af) + wash_fill_col * af;
				col = col * (1.0 - ar) + wash_rim_col * ar;
			}
		}

		// 3. Soft 2-step drifting cloud shadows on parchment (skip major settlements)
		if (cloud_coverage > 0.01 && !near_city(p)) {
			vec2 cp = floor((p - floor(vec2(1.0, 0.35) * sim_time * cloud_speed)) * 0.5) * 2.0;
			float cn = clamp((fbm2(vec2(cp.x * 0.78, cp.y * 1.15) * 0.016) - 0.25) / 0.50, 0.0, 1.0);
			float dk = (cn > 1.0 - cloud_coverage * 0.46) ? cloud_core_dark
			         : (cn > 1.0 - cloud_coverage) ? cloud_rim_dark : 0.0;
			if (dk > 0.0) col *= vec3(1.0 - dk * 1.08, 1.0 - dk, 1.0 - dk * 0.86);
		}
		c.rgb = clamp(col, 0.0, 1.0);
	}
	COLOR = c;
}
```

**Part B — tabletop candlelight (`overview_candle`, single `SubViewport` pass):**
```glsl
shader_type canvas_item;

uniform vec2 tex_size = vec2(960.0, 540.0);
uniform vec4 over_rect = vec4(224.0, 14.0, 736.0, 526.0); // parchment rect inside viewport
uniform int hour_mode = 0;       // 0 noon, 1 dawn, 2 dusk, 3 twilight, 4 night
uniform float hour_strength = 0.0;
uniform vec2 candle_pos = vec2(470.0, 240.0);
uniform float candle_flick = 1.0;                         // 4 Hz stepped flicker +/- 0.028
uniform vec3 center_warm = vec3(0.85, 0.67, 0.42);
uniform vec3 edge_dark = vec3(0.22, 0.15, 0.10);
uniform vec3 desk_mult = vec3(0.32, 0.23, 0.16);
uniform vec3 lamp_col;                                    // locked-palette warm gold
uniform vec3 ember_col;                                   // locked-palette burning ember
uniform int n_cities = 0;
uniform vec4 city_lights[16];    // (vp_x, vp_y, radius_px, kind: 0 gold, 1 burning ember)
uniform float city_glow_k = 0.46;

void fragment() {
	vec2 pf = floor(UV * tex_size);
	vec4 c4 = texelFetch(TEXTURE, ivec2(pf), 0);
	if (hour_mode == 0 || hour_strength <= 0.005) { COLOR = c4; return; }

	vec3 c = c4.rgb;
	bool in_map = pf.x >= over_rect.x && pf.y >= over_rect.y && pf.x < over_rect.z && pf.y < over_rect.w;
	vec2 map_sz = max(over_rect.zw - over_rect.xy, vec2(1.0));
	vec2 p_mid = pf + vec2(0.5);

	// Twilight (3) & Night (4): warm candle falloff to margins, darker desk, crisp 2x2 lamp dots
	vec2 rel = (p_mid - candle_pos) / (map_sz * 0.58);
	float t = clamp((length(rel * vec2(0.96, 1.04)) - 0.16) / 1.08, 0.0, 1.0);
	float fall = t * t * (3.0 - 2.0 * t);
	vec3 paper_m = (center_warm * candle_flick) * (1.0 - fall) + edge_dark * fall;
	vec3 amb = in_map ? paper_m : desk_mult;
	vec3 lit = vec3(1.0) * (1.0 - hour_strength) + amb * hour_strength;

	vec3 glow = vec3(0.0);
	bool is_pin = false; bool pin_burn = false;
	if (in_map && n_cities > 0) {
		for (int i = 0; i < 16; i++) {
			if (i >= n_cities) break;
			vec4 cl = city_lights[i];
			vec2 dd = p_mid - cl.xy;
			if (abs(dd.x) <= 1.0 && abs(dd.y) <= 1.0) { is_pin = true; pin_burn = cl.w > 0.5; }
			float d2 = dot(dd, dd);
			if (d2 < cl.z * cl.z) {
				float k = 1.0 - sqrt(d2) / cl.z;
				vec3 lc = (cl.w > 0.5) ? ember_col : lamp_col;
				glow += lc * (k * k * city_glow_k * hour_strength);
			}
		}
	}
	vec3 m_tot = lit + glow;
	float peak = max(m_tot.r, max(m_tot.g, m_tot.b));
	if (peak > 1.18) m_tot *= 1.18 / peak;
	c = c * m_tot + glow * 0.16;
	if (is_pin) {
		vec3 pin = pin_burn ? ember_col : lamp_col;
		float pk = clamp(hour_strength * 0.92, 0.0, 1.0);
		c = c * (1.0 - pk) + pin * pk;
	}
	COLOR = vec4(clamp(c, 0.0, 1.0), c4.a);
}
```

### Default numbers and why (approved "hybrid")
The approved look pairs **bold strategic/candle presence ("level B")** with **restrained, airy weather and clouds ("level A")**:
- **Candlelight & desk (B):** `center_warm (0.85, 0.67, 0.42)`, `edge_dark (0.22, 0.15, 0.10)`, `desk_mult (0.32, 0.23, 0.16)`, off-center candle `(0.48, 0.44)` of sheet, 4-Hz stepped flicker `±0.028`, 16-px inner frame rim shadow (`-18%`), hour strengths `dawn 0.38 / dusk 0.50 / twilight 0.66 / night 1.0`. City halos `radius = 8 px`, `city_glow_k = 0.46`, peak clamped `1.18`, plus crisp `2×2` un-darkened lamp dots — immediately reads as a candlelit desk with zero bloom haze.
- **Territory wash, arrows, seals (B):** `wash_alpha = 0.42`, `wash_rim_alpha = 0.60`, `wash_grain = 0.34`; `3 px` dashed march arrows with 1-px paper halo; `11×11` px seal stamps — stays legible even at 1280×800 without erasing rivers or mountain strokes.
- **Clouds & ink-dot weather (A):** `cloud_coverage = 0.24` clear / `0.42` wet, darkening `0.08` rim / `0.14` core at `1.8 px/s`; `weather_ink_density = 0.65`, `weather_patch_tint = 0.10`; rain `8 fps`, snow `4 fps`, dust `8 fps`, mist `2 fps`; clear radius `9–11 px` around major settlements — keeps daytime parchment clean and avoids particle clutter.
- **River glint:** `2.0 fps`, threshold `0.948` — rare 1-px glints keep overview rivers alive without flickering.

### Common mistakes
- **Leaving close-zoom effects active at overview zoom:** close-zoom weather streaks ruin the paper feel, static close-zoom smoke icons double up with overview coiled ink smoke (forcing awkward offsets), and leaving close-zoom bloom viewports running blurs the sheet and wastes GPU time. Hide close-zoom weather and legacy smoke icons, and pause bloom viewports whenever `zoom == 0`.
- **Labels covered by stamps or weather:** draw the ink overlay *below* UI labels, test seal offsets against screen-space label rects, and clear clouds/weather around settlement radii.
- **Dark-ink rain vanishing at night:** rain drawn in dark ink disappears over darkened forests at night — switch rain marks to light cool-grey palette shades at night/twilight.
- **Leaving overview resets close-zoom shaders:** calling `set_season()` during overview deactivation can overwrite a close-zoom living water shader; always re-sync close-zoom materials right after overview exits.
- **Checking only one resolution:** candle corner darkening and vertical scroll clipping read differently at 1280×800 vs 1920×1080 — inspect both plus a 1:1 crop.
- **Trial notes:** pure level A (brighter night margins, lighter wash, 2-px arrows) and pure level B (heavier clouds + denser weather marks) were compared in round 1; the hybrid won for readability. Because `overview_candle` and the translucent ink wash intentionally multiply/blend over the base sheet, a final lit night capture will contain shaded colors outside the base palette; if a project must stay strictly palette-locked even *after* lighting, quantize the candle falloff into discrete LUT-row rings instead of multiplicative tinting (trial note — not tested in the approved scene).

### How to check
1. **Multi-resolution & state stills:** capture every target resolution (e.g. 1920×1080 and 1280×800, plus a 1:1 close crop) across day clear, night candlelight, active ink-dot rain/snow, and campaign day progression — plus a close-zoom capture confirming overview code has zero effect when zoomed in.
2. **Motion GIFs:** record real-time GIFs (and 4-frame strips) at true zoom for cloud drift + river glint + flags, march-arrow progression, and candle flicker + night weather marks.
3. **Shader and palette audit:** run `shader_audit.py --strict` on both shaders (0 filter/equality problems) and `--images` on the ink-mark sprite atlas (0 off-palette pixels) plus an unlit daytime overview capture (wash/lighting off) to confirm the base sheet and ink marks stay inside the locked palette.
