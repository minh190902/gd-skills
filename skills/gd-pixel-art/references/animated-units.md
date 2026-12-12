# Animated units: the hybrid frame route

Use this for characters and units with many frames (idle, walk, attack, hit, several factions) where every frame must look hand-painted **and** stay the same person, weapon and outfit from frame to frame. It packages one owner-approved campaign (a spearman at about 48 px, 18 frames, three factions, ten experiment rounds). Numbers are evidence from that campaign, not targets; lock your own per game. Items marked *trial note* were decided on paper but not yet signed off by eye.

## Contents
- [The problem it solves](#the-problem-it-solves)
- [Architectures compared](#architectures-compared)
- [The hybrid frame pipeline](#the-hybrid-frame-pipeline)
- [Lighting for units](#lighting-for-units)
- [What failed and why](#what-failed-and-why)
- [Cost model](#cost-model)
- [Measuring frames honestly](#measuring-frames-honestly)
- [Tools and licences worth knowing](#tools-and-licences-worth-knowing)

## The problem it solves
- A pure 3D render through the pixel steps ([routes.md](routes.md#3d-render-to-pixel)) holds pose and frames, but at unit size it reads as "colour patches stitched together, crude".
- An AI repaint of each strip looks best in a still, but **every AI call is its own source of error**: the spearhead changed shape between frames (a sickle in one, a short pike in another), the head drifted 18-40 % between idle frames, and walk flicker was 34 % of pixels.
- Code patches per frame (fix the hand here, the collar there) improve a few frames, then each new rule breaks another frame.

The fix is to let AI paint at the **design level** (a few keyframes, once) and let deterministic data (UV, depth, sockets) carry that paint to every frame.

## Architectures compared
| | Strip repaint + locked weapon | Pure UV lookup (texture painted once) | Paper doll per pose | **Hybrid frame (approved)** |
|---|---|---|---|---|
| Frame-to-frame consistency | medium; cloth flickers, weapon fixed only if stamped | highest, but smears or breaks clusters where UVs stretch | high if hand-drawn well | high: identity by UV and stamps |
| Hand-painted quality | high | medium: "texture glued on 3D" | high (manual) | high: AI paints the keyframes |
| AI calls per unit type | 1 per strip of up to ~10 frames | 1-2 | very many, or all by hand | ~1 per motion group |
| New faction | LUT if colours decode | LUT | LUT | LUT, safe (decode arbitrated by material pass) |
| New motion | 1-2 calls | 0 (render only) | redraw every layer | 1 call for its keyframes, 0 if existing keyframes cover it |
| Runtime | one indexed sprite | one indexed sprite | many stacked sprites per unit | one indexed sprite, everything baked |

## The hybrid frame pipeline
1. **One rig per body type**, shared by every unit of that type, with a pose library per motion (idle, walk, attack, hit, fall). Different weapons change only the hand pose through sockets.
2. **Export deterministic passes for every frame** at 1x, no anti-aliasing, raw colour: UV (R, G = u, v; B = island id), depth, material id, part id, normal, and socket data (hand and weapon positions on whole pixels plus angle, in a metadata file). A bare-body mask per frame lets a script check that clothing stays inside "body + cloth thickness".
3. **Pick 3-5 keyframes per motion group** (the extremes of the motion) and send them to the AI in **one image**, enlarged (for example x8) on a flat key background, with a **trace-and-polish** prompt:
   - keep the silhouette, pose, every body part's pixel position, the coarse grid and the palette; "this is a trace-and-polish job, not a redesign";
   - name what not to do: do not bend the arms differently, do not add a hand on the hip, do not add an outline all around the figure, do not lighten the tunic, do not change the weapon;
   - improve only inside the shapes: the face (one clear eye, brow, chin shadow), hands (a chunky fist with finger blocks), cloth as a few large flat tone masses with clean stair-step diagonals, shadow-side-only outline;
   - your own approved sprite may go in as a stroke-quality reference, marked "do not copy pose or proportions".
   A free "redraw it more beautifully" prompt changed the pose (hand on hip) and wrapped the figure in a black outline; trace-and-polish kept the silhouette at IoU 0.90-0.94, and 0.80-0.92 on hard poses (lunges, recoils).
4. **Post-process the AI image** before anything else: detect its grid (the model's grids were 94-96 % regular), sample one cell centre per art pixel, lock to the unit's palette, take alpha from the **pre-AI silhouette**, and fill any pixel the AI left empty from the pre-AI frame.
5. **Back-project** each keyframe into the per-part texture through that frame's UV pass.
6. **Propagate to every frame by UV lookup**, part by part, with z order from depth (a hand in front still covers the shaft when its depth is nearer).
7. **Rigid parts are stamps, not UV paint:** the head and face, and the weapon tip, are cut from the keyframes and placed per frame by socket position and depth, pixel for pixel. A stamp moves with the part it sits on (breathing that lifts head and upper body 1 px must lift the whole block; lifting only half tore a visible line across the chest).
8. **Thin shafts are drawn, not textured:** one line 1 px wide along the socket axis, two tones (lit top, dark bottom), one width and one colour pair along its whole length, drawn behind the head and hands by depth. A shaft that went from 1 px to 2 px mid-length read as two objects joined at the shoulder.
9. **Temporal cleanup:** a flip-kill filter (a pixel that differs from its neighbours in time while the previous and next frames agree takes their value), then 8-neighbour orphan cleanup and the shadow-side outline on the composed figure. Without the flip-kill, walk flicker rose 3.6 points.
10. **Decode colours to (material, tone)**, with the material pass as arbiter when one colour belongs to two materials; give each material its own colours so decoding is near unambiguous (5,700-5,900 pixels decoded, 0 ambiguous, 100 % round trip). Force skin, collar and buckle pixels to their material from the pass: otherwise a few wood or steel pixels land on hands and turn red-brown in another faction. Faction swap is then a LUT; check per faction that adjacent materials still separate (one faction's dark trousers merged with its wraps until the LUT gave the wraps lighter steps).
11. Gate every frame with `pixel_check.py` and the faction sheet, then the owner's eye at x2 in the real scene and x4-x8.

## Lighting for units
- **Keep the painted shading.** Per-pixel runtime lighting by normal on a ~48 px sprite flattened the painted masses and speckled trousers and leg wraps, because normals change between frames: match with the painted sprite fell from about 91 % (baked shading) to about 79 % (and 71 % for normals only), and walk flicker rose about 4 points. A day shader that is the identity plus the faction LUT matched the source at 0 pixel difference.
- **Sun variants by tone shift** *(trial note)*: bake one sprite set per sun direction (for example east, noon, west) by shifting tones ±1 step by the frame's normal at bake time, then look up the palette. Still to verify by eye that the shift does not speckle; until then it is a decision, not a proven recipe. Cast shadows follow the variant's sun vector ([lighting-variants.md](lighting-variants.md)).
- **Night** *(trial note)*: a tone-ramp shift for the whole sprite plus a 1-px warm rim on the torch side, computed from the normal on outer edge pixels only, one quantized step, never lighting the interior. A 1-px shaft lit along its whole length by the rim read heavy.
- A horizontal flip mirrors the baked highlight to the other shoulder. Every pixel game accepts this; reduce it by lighting from top-front (near symmetric) rather than by dropping painted light.

## What failed and why
- **Per-frame code patching** (copy a belt from a keyframe, add collar pixels, rebuild one cloth flap, remove stray skin) reached diminishing returns: about an hour and six manual steps for one round, 8-neighbour orphans rose from 5.1 to 8.4 and walk flicker (motion-compensated) got worse. Each patch is a rule that holds for the frames it was tuned on.
- **A turnaround sheet to fill texture holes** (AI paints the unit from several angles, back-projected into the texture): UV holes fell from about 6 % to 4-5 %, but flicker and orphans rose and the result was not clearly prettier. Holes left (inner thigh, armpit) were filled from neighbouring texels one tone down.
- **AI-drawn stamps for hands, and stamps rotated to new angles:** hands pressed together merged into one skin blob; a spearhead at a horizontal angle became a thick 4x12 rectangle, not a point. Draw per-angle stamps by pixel rules instead (a tip as a few pixels lit top, dark bottom), and give hands 2 tones with highlights only in clusters of 2 px or more: 3 tones on a 3x3 hand speckled.
- **UV lookup for hands:** about half the hand texels were holes. Hands are stamps or rule-drawn.
- **Details outside every keyframe's view** (the back leg in a recoil, an elbow) still show as dark holes: add a keyframe from that motion rather than patching.

## Cost model
- **Strip repaint:** 1 AI call per strip of up to ~10 frames, 3-5 per unit type, again for every new motion. Prettiest in a still, but it flickers (walk 34 %) and bakes each call's errors (weapon shape, face) into that strip.
- **Hybrid frame:** ~1 AI call per motion group (its 3-5 keyframes in one image). A new 8-frame motion (attack 5 + hit 3) cost one call plus one round of pose fixes in the rig; walk flicker 16-17 %, weapon tip identical across frames.
- Ask for 2-3 candidates of the keyframe image only when quota allows; the rest of the chain is deterministic and reruns for free.

## Measuring frames honestly
Lenient metrics made weaker rounds look like wins. Use these definitions, state them on the sheet, and have a second agent re-measure before claiming a result ([review-loop.md](review-loop.md#metrics-in-a-review)):
| Measure | Correct definition | The lenient trap |
|---|---|---|
| Flicker A (overlap) | % of pixels opaque in both consecutive frames (closed loop) whose colour changed, all frames sharing the foot anchor | — |
| Flicker C (motion-compensated) | per part: shift the part's mask (±4 px) to best fit the next frame, then count colour changes; the meaningful flicker for walks | "same part only" (count only pixels with the same part id in both frames) drops every pixel that changed part: it reported 2.1 % where overlap measured 6.1 %, and ranked an AI cloth pass as calmest when motion-compensated flicker showed it noisier (26.5 vs 23.0) |
| Similarity to the painted reference | matching colours over the **union** of both silhouettes, best shift | over the **intersection**: 93.1 % "beat the reference" where union gave 88.0 %, under the 90 % bar |
| Orphans | a pixel with no same-colour **8-neighbour**, so 1-px diagonals (shafts, strands) are not orphans | 4-neighbour counting doubled or tripled the count (19.8 vs 6.1) and blamed the diagonal shaft instead of the real orphans on hands and neck |
| Weapon tip | steel pixels within ~10 px of the tip socket, IoU against the group's first frame at the best ±3 px shift, by shape and by colour | rounding 0.944 to "1.000, perfect": a 1-px offset in 4 of 6 frames |
| Head identity | head box of each idle frame against frame 0, best shift, % differing over the union; target under 5 % | — |
- Read flicker per motion type: attack and hit change pose strongly (50 %+ is pose, not colour noise); judge them by eye in a clip.
- Split idle flicker by band (head, torso, legs) before naming a cause: "the fixed head stamp flickers while breathing" was wrong; head and upper body moved 1 px together, and the real flicker was the neck and a tear line.
- Decoding "100 % clear" means no ambiguous pixel, not correct materials: 9-14 % of pixels disagreed with the material pass (most legitimately, such as ink painted on cloth). Count disagreements inside skin, collar and buckle separately and require 0.
- At x2 on grass, rounds were indistinguishable except the weapon tip. Always show the x2 in-scene row next to the x8 crops, and keep the owner's eye as the gate.

## Tools and licences worth knowing
Researched for this route, not all tried. Check each licence again before use ([routes.md](routes.md#licence-chain-and-records)).
- Pixel-Unwrapper (MIT, Blender add-on): UV layouts with texels on a straight pixel grid, so one texel is about one art pixel and lookups smear less.
- Pixel fixers for AI output: pixeldetector (MIT), PixelOE (Apache-2.0), unfake.js (MIT), spritefusion-pixel-snapper (MIT). Compare with your own regrid step on a sheet.
- Palette swap and quantized lighting in Godot 4: KoBeWi Godot-Palette-Swap-Shader (MIT), picky-pixels (MIT).
- The Universal LPC spritesheet generator is a good model for layer x motion x frame schemas and z order; its code is GPL-3.0 and its assets have mixed licences: ideas only.
- An open local model gives real masks, fixed seeds and a style LoRA: SDXL (OpenRAIL++) with ControlNet union (xinsir6 ControlNetPlus, Apache-2.0) and IP-Adapter (Apache-2.0); FLUX.1 schnell is Apache-2.0, while FLUX.1 dev restricts use of the model to non-commercial purposes: avoid it for a commercial game. Training a LoRA on another service's outputs may break that service's terms (some forbid it explicitly): read them first.
