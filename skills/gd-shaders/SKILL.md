---
name: gd-shaders
description: Uses shaders to multiply art instead of drawing more of it — recolors, faction or team colors, unit states (acted, hit, selected, disabled), dissolves, time of day and weather, dialogue speaker dimming, flashbacks — while keeping the game's art style rules (pixel grid, locked palette, cel bands). Plans which variants a shader makes and which must be drawn, gives the technique per style, and audits shader files, texture filtering and rendered images against the palette with shader_audit.py. Use when the user asks what a shader is or how it helps make assets, wants many variants of an asset cheaply, plans visual states or effects, writes or reviews a shader, or says pixel art looks blurry, colors drift outside the palette, or a recolor looks muddy (in any language). Not for choosing the art direction itself, deciding whether a feature belongs in the game, or engine performance profiling.
---

# GD Shaders — one asset, many variants, same style

A **shader** is a small program the GPU runs for every vertex (vertex shader) or every pixel (fragment shader) while drawing. The image file is data; the shader decides what color each pixel ends up on screen. For a small team that cannot draw much, this is a multiplier: one source asset plus a shader gives recolors, states, times of day and effects that would otherwise each be a new drawing.

A shader does not make the source art better. It multiplies whatever quality the source has, and it can quietly break the style (blurred pixels, colors outside a locked palette). This skill does both halves: plan what to multiply, and keep the style intact.

## Sources of truth (read first)
- The art rules: art bible or style guide, `DECISIONS.md` entries on art, `PROJECT.md` pillars. Resolution, palette, outline rules and scaling rules there **win** over any recipe here.
- The `shaders` object in the game's `gd.config.json` (style, palette file): what the audit enforces.
- Existing shaders and the scenes that use them. Read them before proposing a new one: two shaders that each remap colors in a different way is how a style drifts.

## Tool: the shader audit
`<skill_dir>` is the directory containing this skill. TARGET is the game root: a Godot project, a Unity project (it reads texture import settings in `.meta` files), a web game (WebGL filters, canvas smoothing), or any folder with text shaders.
```bash
python -I <skill_dir>/scripts/shader_audit.py <game_root>                          # shaders + texture filter settings
python -I <skill_dir>/scripts/shader_audit.py <game_root> --images shots/ a.png    # + rendered PNGs vs the palette
python -I <skill_dir>/scripts/shader_audit.py <game_root> --palette pal.hex --json --strict
```
- Problems (exit 1): a lookup texture not filtered nearest (`lut-filter`), linear filtering in a pixel game (`linear-filter`; for Unity texture imports `unity-filter`), colors compared with `==` (`color-equality`), a literal output color outside the palette (`off-palette`), a pixel game whose project default filter is linear and nothing sets nearest (`filter-default`), image pixels outside the palette (`off-palette-pixels`).
- Notes (exit 1 only with `--strict`): key colors in `distance()` outside the palette, `mix`/`smoothstep`/modulate on the output (`blend`), samplers with no filter hint, nearest set only in code, semi-transparent pixels in pixel art, Unity mipmaps or compression on pixel or palette textures (`mipmaps`, `compression`), a web canvas with smoothing left on (`canvas-smoothing`).
- Configuration lives in the `shaders` object of `docs/design/gd.config.json` (`style`, `palette`, `lookup_names`, `paths`, `exclude`, `tolerance`, `image_tolerance`); the script's docstring lists them. The palette can be a PNG (every color in it, so a LUT texture works), `.hex`, `.gpl` or `.json`. Setting a palette declares the game palette-locked.
- What it cannot see: shader code kept inside strings in scripts, colors computed at run time, colors set from game code (modulate, uniforms). That is why the final check is a **rendered screenshot** through `--images`: the audit of the source catches the cause early, the image check catches everything that reaches the screen.

## When not to use
- Choosing the art direction or what an asset depicts → `gd-originality` (and the art bible); this skill starts once the style is fixed.
- Whether a state or effect is readable to the player (can they tell "already acted" from "selected"?) → `gd-ux-audit`. A shader that looks good but reads badly is a UX problem.
- Whether the feature behind the effect belongs in the game → `gd-design-review`.
- How many assets the game needs, art budget, what to cut → `gd-production-plan`; use this skill to shrink the drawn part of that list.
- Testing a whole visual direction with players → `gd-prototype`, then `gd-playtest`.
- Frame-time profiling, GPU compatibility and engine bugs are engineering, not design: use the engine's docs and profiler.

## 1. Shader or drawn asset?

Ask: **"Is the variant the same picture, with each X turned into Y?"** If yes, a shader makes it. If the shape changes, someone draws it.

| A shader makes it (same shape, new colors or a pixel rule) | Must be drawn (new shape) |
|---|---|
| Faction, team or rarity colors; skin, hair, cloth recolors | A new silhouette, costume cut, weapon shape |
| Acted/disabled grey, hit flash, poison tint, selected outline | Facial expressions, poses, gestures |
| Death or teleport dissolve, spawn wipe | Animation frames with new body positions |
| Time of day, weather grade, indoor/outdoor light | A new location, a destroyed version of a building |
| Dimming the character who is not speaking, flashback grade | A character who ages, is wounded in a visible place |
| Wind sway of grass or cloth (with a mask), water shimmer | Large deformation (a pixel-art body bending) |

Mixed cases split: draw the shape once, let the shader do every color version. Count the saving before building: drawn assets × variants versus drawn assets + one shader. If the shader saves fewer than a handful of drawings, drawing is simpler.

## 2. Match the technique to the style

| Style | Do | Do not |
|---|---|---|
| **Pixel art, palette-locked** | Remap color *to color*: read the pixel, find its palette index, output another palette entry (a lookup texture, one row per variant). Nearest filtering everywhere, integer scaling, fades and dissolves with an ordered dither pattern, effects stepped on the art's pixel grid | `mix`, alpha fades, blur, bloom, smooth gradients, multiplying by a tint or modulate after the remap, sub-pixel movement |
| **Pixel art, free palette** | Nearest filtering, integer scale, effects quantized to the art's pixel grid; tints are allowed but test them on the darkest and lightest colors | Linear filtering, mipmaps on sprites drawn at 1:1, rotation of low-res sprites |
| **Flat / cel shaded** | Hard bands with `step` or a ramp texture sampled nearest, outlines from neighbor alpha, a fixed number of light bands | `smoothstep` across a band edge, soft shadows that add new in-between colors |
| **Painted / smooth** | Tints, `mix`, soft gradients, glow, distortion; linear filtering and mipmaps are fine | Hard-coded colors that ignore the scene grade |
| **3D rendered to sprites** | Toon ramp + rim + outline in the 3D tool, render with anti-aliasing off, then remap to the palette and check with `--images` | Shipping the raw render: its anti-aliased edges are full of off-palette colors |

## 3. Making assets that shaders can use

The source asset has to carry the information the shader needs. Decide this before drawing, because it changes how assets are drawn.
- **Region masks**: which pixels are cloth, hair, skin, metal. Either a second image with one channel per region (R = cloth, G = hair, B = trim), or reserved source colors that only that region uses. Reserved colors are cheaper for pixel art: draw the cloth in a fixed set of "key" shades and the shader remaps only those.
- **Palette lookup textures (LUT)**: row 0 holds the base palette, each further row holds one variant (darker band, night, faction B), in the same column order. The shader finds the pixel's column once and reads any row. Keep the layout written down next to the texture.
- **Index maps** instead of a search: a shader that loops over the whole palette for each pixel to find the nearest entry works, but it costs a loop per pixel. Baking each sprite's palette index into a channel (or a separate index texture) makes it one read.
- **Colors that must never change** (outline, eye highlight, UI markers): list them and skip them in every remap.
- **Masks for motion**: a sway or shimmer needs to know which pixels move (a channel, or reserved colors), otherwise the whole sprite wobbles.

## 4. Workflow A — plan variants for an asset set
1. List the assets (characters, units, tiles, portraits) and, for each, every variant the design needs: factions, states, times of day, story moments. Use the design docs, not guesses.
2. Mark each variant shader or drawn with the test in section 1.
3. Pick the technique per variant from section 2, by the game's style.
4. Write down what the source must carry (section 3): masks, reserved colors, LUT rows.
5. Count: drawings needed without shaders, drawings needed with them, shaders to write. Report the saving in numbers.
6. Name the readability risk of each state variant and hand it to `gd-ux-audit` (color-only differences fail for color-blind players: pair a color change with a shape, outline or icon).
7. Set `shaders` in `gd.config.json` (style and palette) so the audit enforces the style from the first shader on.

## 5. Workflow B — review or debug shaders
1. Run `shader_audit.py <game_root>`. Fix problems first; read every note and decide it, do not just silence it. The audit only sees shader files: it is the start of the review, not the review.
2. **Trace every input from game code.** For each uniform and for modulate/vertex color, search the scripts for who sets it, when, and whether something else sets it again (a light or shadow update every frame, a state change, a tween). Write the table: input → setters → what each setter means. The serious bugs live here: two features driving one uniform (shadow and "already acted" both writing a darkness step, so one erases the other), a tint applied by code after the shader's remap, a timer in seconds that looks different at 30 and 60 fps.
3. **Check the data the shader relies on.** For a LUT, decode it and look at each column across rows: entries that collapse (two steps giving the same color), jumps to a different hue, near-duplicate palette colors that a nearest-color search can confuse. For sprites, check they stay in the palette and keep a transparent margin if an outline is planned.
4. For a palette-locked game, render a screenshot of each state and time of day (or capture the viewport in a test) and run `--images` on them. A clean source audit with dirty images means a blend happens at run time: modulate, a tint set from code, a post-process.
5. Typical causes, in order of how often they appear:
   - Linear filtering somewhere (a viewport, a texture import, a sampler without a hint) → blur and new colors on every edge.
   - A grade or tint applied **after** the palette remap → each lit pixel becomes a new color. Move the grade into the LUT (a row per time of day) or remap again after it.
   - Modulate or vertex color multiplying the shader output → same effect. Feed the state to the shader as a uniform instead and remap.
   - A hard-coded color picked by eye → use the palette entry, or read it from the LUT.
   - Exact `==` on colors → fails at random. Compare with a small distance or compare indices.
6. Report like this:

```
Shader audit — <game> (<style>, <N> palette colors)
Problems: <count> — <path:line> <code>: <one line> → <fix>
Inputs traced: <uniform/modulate> ← <setters> · conflicts: <none | which states overwrite which>
Notes decided: <path:line> <code>: keep (reason) | fix (how)
Image check: <files> · <off-palette pixels> · <worst file>
Next: <one step>
```

## 6. Recipes
Ready shader sketches (palette remap by LUT row, state flash and grey, outline from neighbors, ordered-dither dissolve, time-of-day row swap, speaker dimming, stepped wind sway, water shimmer on the pixel grid) and engine notes for Godot, Unity and web: [references/shader-recipes.md](references/shader-recipes.md). Adapt them to the project's existing shaders rather than adding a parallel system.

## Principles
- **Style rules first, effects second.** An effect that breaks the pixel grid or the palette is a bug, however nice it looks in a still.
- **One remap system per game.** Every color change goes through the same palette or LUT path, so the audit has one thing to check.
- **The screen is the truth.** Check rendered images, not only shader code.
- **A shader multiplies; it does not repair.** Weak source art stays weak in every variant; fix the source.
- **States must read without color.** Pair each color state with a shape or outline change.
