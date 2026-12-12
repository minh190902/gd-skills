# Time-of-day lighting variants

Use this when a game shifts sun direction across the day (morning, noon, afternoon, night) rather than holding one permanent light angle. Numbers, variant counts and vectors below are generic starting examples; lock each game's exact set in its art rules.

## Why one baked light fails time of day
An asset pre-shaded from a single fixed sun direction cannot convey time of day. If morning sun enters from the east while a tree or prop is shaded for west sun, players cannot read the light direction; runtime colour tinting changes the mood, not which face is lit.

## Directional set plus an unlit night variant
Give volume-bearing assets (trees, bushes, buildings, standing props) one baked variant per sun direction plus an unlit night variant. For example, a four-variant set:
- **Morning (sun from right / east):** lit on the right face, shaded on the left, cast shadow leaning left.
- **Noon (sun overhead):** lit on top with balanced sides, short shadow mostly under the base.
- **Afternoon (sun from left / west):** lit on the left face, shaded on the right, cast shadow leaning right.
- **Night (unlit):** no directional sun, no cast shadow.

The engine selects the variant for the hour, then layers runtime ambient tinting and dynamic point lights (torches, lanterns, fires) on top. How to change variants (a cut or a blend) is a per-game decision. Animated units keep their painted shading and get one baked set per sun direction by a ±1 tone shift from the normal, plus a night tone ramp with a 1-px warm rim (trial note, not yet signed off by eye): [animated-units.md](animated-units.md#lighting-for-units).

## Night is unlit, never pre-darkened
Draw the night variant with **no directional sun** at **normal material brightness**: no sunlit highlight face and no one-sided shadow. Darkness and cool night hues are the runtime ambient pass's job.
- **Do not pre-darken the night sprite:** a sprite already painted dark gets multiplied again by runtime night ambient and collapses into a flat charcoal silhouette ("double-darkening").
- **Do not reuse the noon/overhead variant for night:** its top-lit canopy or roof stays brightly lit after dark.

## Why normal maps were dropped at small sizes
A neutral sprite plus a normal map shaded at run time was tested and rejected at small pixel sizes: AI-drawn normal maps came out coarse and dark, and normal maps derived automatically from sprites came out speckled. At small art resolutions, pre-baked directional variants read far more clearly and stay within the palette.

## Making the variants per route
- **AI route:** pass the approved base asset as the input image with an exact-preservation prompt — *"Redraw EXACTLY the `<subject>` in the input image: same silhouette, same shapes and clusters in the same places, same structure, same size and framing; change only the lighting"* — then run the exact same grid-packing, Lab palette-lock, cleanup and shadow-side outline steps ([routes.md](routes.md#ai-organic-assets-key-pack-lock)).
- **Code route:** re-run the asset generator with the sun-direction parameter. When adding a sun-direction parameter to an existing bake tool, keep the default producing byte-identical output to the previous tool (verify by comparing hashes before and after; [routes.md](routes.md#bake-chain-hygiene)).
- **3D route:** re-render the same scene with the directional light moved per variant, and flat/ambient fill for the unlit night variant.

## Shadows and outlines per variant
- **Cast shadow:** every directional sun variant casts a ground shadow along that variant's sun vector, matching the vector, darkness and edge style shared with trees and buildings ([eye-rules.md](eye-rules.md#grounding-props)). Keep the vectors in one place the bake tools read (one function or config entry, not a copy per tool): morning and afternoon mirror each other, noon is short and tucked under the base, night has **no cast shadow**. Lock the exact offsets per game on a sheet next to the trees; there is no tested default.
- **Contact shadow in every variant:** keep the tight dark contact shadow directly under the object's base in all variants, including night, so the object never detaches from the ground after dark.
- **Same silhouette across variants (trial note, not yet owner-approved):** keep one opaque mask for every variant of an asset so it does not shift when the hour switches; recolour border pixels rather than deleting or adding them. In a trial on small outlined props (14-24 px), dropping the lit-side outline this way made the props read as soft blobs and the sun side hard to tell at x4: decide on a sheet per family whether small props keep a full outline.
- **Shadow-side outline only, never on the ground-contact line** (owner-approved for trees and bushes; for small outlined props choose per family on a sheet, see the trial note above): place the 1-px material outline (darkest step of each material's own ramp) along the shadow-facing outer flank of each variant, and **never** along the edge touching the ground (base contact uses the contact shadow and earth-blended base shading). *Trial notes, not yet owner-approved:* dropping the lit-side outer outline still keeps **interior structural creases** (for example a jar's back mouth rim or a tied sack's neck fold) shaded in a mid-dark material step so small silhouettes do not flatten against light ground. For ground-resting props without an overhanging edge, noon can limit the dark rim to lower curved flanks below the widest shoulder (above ground contact) and unlit night omits directional side outlines. *(Untested idea for canopy overhangs to verify per game on a sheet: outline the side opposite the sun plus overhanging lower canopy edges on side-lit variants, and overhanging lower edges only on noon and night variants.)*

## Checking lighting variants on a sheet
Every comparison sheet for directional variants must include:
1. The current/baseline sprite alongside every variant at 1x and zoomed (for example x4), on the game's ground texture with grounding applied.
2. **A runtime-lighting simulation row** — at minimum multiplying the night variant and a daytime variant by the game's runtime night ambient tint (for example a cool blue-tinted factor around 0.35-0.5) — so double-darkening on the night variant and stray sunlit faces on the daytime variant are visible before sign-off.
3. Capture parameters (season, time of day, ambient factor, zoom) stamped in the captions.
4. **Layout with `compare_sheet.py --cols`:** because `--cols N` takes a single `--zoom` value, put the zoomed rows (for example `--zoom 4`) in the grid, query `--json` for the column `x` ranges, and pass pixel-aligned `x1` and pre-zoomed runtime-ambient simulation strips via `--append` (pass `--font` with a TrueType font covering the owner's language for captions).
