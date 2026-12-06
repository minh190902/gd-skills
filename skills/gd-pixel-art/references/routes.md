# Routes: code, 3D render, AI image, hybrids

Each route ends at the same gate: the art sits on one whole-pixel grid, uses the shared palette within the family's colour cap, follows the family's shading recipe and outline rule, and passes `pixel_check.py` (and `shader_audit.py --images` from `gd-shaders` for a palette-locked game). The owner then judges it on a sheet. Numbers below are starting points, tune per game.

## Contents
- [Choosing by experiment](#choosing-by-experiment)
- [Code route](#code-route)
- [3D render to pixel](#3d-render-to-pixel)
- [AI image to pixel](#ai-image-to-pixel) (scene art: [clean up after forcing](#ai-scene-art-clean-up-after-forcing))
- [Hybrids that worked](#hybrids-that-worked)
- [Layered assets](#layered-assets)
- [Licence chain and records](#licence-chain-and-records)
- [Bake chain hygiene](#bake-chain-hygiene)

## Choosing by experiment
1. Pick one real asset of the family (not an easy one).
2. Make it by two or three routes, each through the full gate above, at the real size.
3. Put them on one `compare_sheet.py` sheet with the current version, plus in-engine captures in composite.
4. Count the whole cost: time per asset including fixes, how well the route holds across 20 assets of the family, licence risk, how easy a rebake is.
5. The owner picks. Record the route per family in the art rules.

Where each route tends to land (verify for your game):
- Code wins ground, tiles, simple props, effects and overlays: consistent, cheap to vary, rebakes exactly.
- 3D wins units with many frames and buildings: one camera, one light, frames for free.
- AI wins portraits, scenes and cover art, where code is weakest and consistency across many assets matters less.
- AI is poor as a tile or tree source: in one trial under a third of AI trees were usable, tiles did not seam and the tile grid was not detectable.

## Code route
- Draw from rules: material ramps (4 steps), a fixed light direction, shapes from a few parameters, a seed per instance so variation is reproducible.
- Variation without repetition: clusters with jittered offsets and sizes, not rows; curved plots, not one shape per tile.
- A family shares one shading function. A second function for a sibling family (bamboo next to round trees) reads as a second art set.
- Code is best at thin details (shafts, ropes, fence rails, outlines), which break up in 3D renders and AI images: draw them by code on top of other routes.
- Code-drawn effect libraries are a licence-clean source when their licence allows it: pixelfx (MIT, github.com/patch-gg/pixelfx) draws animated effects such as fire and candle flames by code, which can be locked to the palette. It does not turn images into pixel art.
- Weak points: faces and named characters look generic ("everyone shares one face"), large organic shapes look like cut paper ("stage set"). Do not force the code route there.

## 3D render to pixel
1. Block out in 3D at the right size against the scale ruler (a person-height reference object in every scene).
2. Use the game's camera: one oblique projection for all objects, fixed once.
3. Render passes, not a final image: an id pass (which material each pixel is), a shade pass (light amount), optionally a colour pass. Anti-aliasing off.
4. Map to pixels: sample one value per art pixel (centre sample, not average), turn the shade into the material's 4 steps by percentile within each material (so every material uses its full ramp), then palette colours by id and step.
5. Outline per the family rule, on the composed object.
6. Fix render faults at the source, not by tuning thresholds: missing faces, inverted normals, a ground plane bleeding into the object, a white-blown helmet, gaps where parts meet. Check each object at x4. Stray dots, triangles or small rings in the middle of a flat area are usually a hidden block poking through the one that covers it (hair through a cap): find it before fixing pixels, and drop the hidden block when the cover encloses it rather than growing the cover.
7. Thin details by code afterwards; hand-fix only what a rule cannot express, and keep the fix in the recipe.
8. Animation: pose a rig, bake each frame through the same steps; bake the light per frame. Never rotate pre-baked pieces in the engine.
- **Keep a minimal block kit** (sphere, cone, cylinder, ring, cut) and add a block type when the ones you have cannot make a new shape, instead of forcing it: thin rods built from chains of spheres took minutes per face, a six-sided cylinder took seconds.
- **Tilt objects with a wide top surface seen at eye level** (a conical hat, a basket) by roughly 10-15 degrees so the top shows as an oval with a rim shadow, and cut structure into it (ridge, rings, ribs, knob): seen flat-on it collapses into a one-colour triangle.
- Failure modes seen: 3D heads on small bodies (blurry, white), normal maps on small sprites (change a few pixels, make units dark and cold, add hundreds of colours at night), stylised primitives standing in for real models ("cone people", "lollipop trees").

## AI image to pixel
1. **Layout first.** Where position, scale and camera matter, give the model a layout made by code or 3D (block-out render, mask) and let it paint material over it. The model invents objects and moves things by a few pixels when it redraws.
2. **Style sample.** One approved image (made inside the clean licence chain) is passed with every request so the set keeps one voice.
3. **Edit from the approved image, not from text.** For a new expression or a night variant, edit the approved image and change only that; regenerating from text changes the person (clothes, hair, beard) or the buildings. To redo one feature of a shipped face (an expression), give the shipped image enlarged x8 as the input and replace only the eye and mouth boxes; nose and cheeks stay those of the neutral face, so the person does not drift.
4. **Generate 2-3, pick one.** Not 20, and not one: a single option leaves the owner nothing to pick and a failed one only a code fix, so ask for a second while quota remains. Edit from the nearest approved ancestor inside the clean chain, never from a later version that passed through a source with weaker terms. Two runs of one prompt can differ by only a few dozen pixels: give each option its own instruction (one real difference). Assets meant to look neutral (shared background faces) leave little room: accept close options or vary another axis.
5. **Never trust the requested size or the "pixel art" label.** Models ignore requested resolutions and paint soft "pixels" of uneven size. Detect the real grid with a pixel fixer (grid detection, then one colour per cell), then pack to that grid. A home-made "palette first, most common colour per cell" downscale was blotchy; smooth downscale then quantize was speckled. `pixel_check.py` flags an unfixed AI image as `non-uniform-grid`.
6. **Palette-lock by zone.** Give each subject its own ramps (skin, hair, cloth, metal) and lock each zone to its ramps, not the whole image to the nearest palette colour: a global nearest-colour pass turns stubble into a grey beard and moves colours on half the image.
7. **Clean up:** inner lines thinned to 1 px (models add heavy line work), stray light pixels removed, then the family's outline.
8. **Layers** (parallax, a figure over a background) are cut by a mask from the layout, not by asking the model for each layer: a model asked for the near layer redraws the whole scene.
9. Named characters are drawn separately and composited, so one face stays one face across scenes.
10. **Describe period or niche objects by shape, not by name.** A model asked for an old garment or tool by its historical name often draws another object (a tall tiered hat for a low flat-topped cap). Describe the shape in words (flat top, low, closed over the hair knot) and check the result against a source before building on it; drop images that do not match.
11. **Code passes after the AI step take the variant as a parameter.** A cleanup or style pass written for the base variant (a neutral expression, a day image) erases what the other variants change: one flattened raised brows and trimmed an open mouth back to a closed line, so a clear fear face came out almost neutral. Each pass gets the variant (expression, state) as an input; overlays the pass would cover (sweat, tears) go on after it; each variant is compared before and after the pass (`compare_sheet.py --diff`): a change outside what the pass is for is a bug in the pass.
- Failure modes seen: lit from the wrong side, inner ink too thick, drift between expressions, invented objects, 16:9 output for a 2:1 frame (render at the model's ratio, then crop), style drift to another region's architecture when asked for a higher resolution.

### AI scene art: clean up after forcing
A painted AI scene forced onto a low grid and then onto the palette breaks up: orphans rose to 9-16 per thousand, blocks warped and textures were lost. Smoothing before the grid (mean-shift, then the most common colour per cell) blurred thin lines. What helped, in this order:
1. Remove clusters of a few pixels, each taken into the colour around it.
2. A morphological open and close per colour region: with step 1 it brought orphans down to 1-4 per thousand, but edges and textures still looked forced.
3. Redraw edges along the layout mask (steps 1 and 8) instead of keeping the edge the forcing left.
4. Replace areas still noisy with a code texture that has a rhythm (planks, roof rows, ripples) in that zone's ramp.
5. Thin details (posts, ropes, blades) by code on top, then the outline and the checker.
Fewer orphans is not the goal: a blotchy scene scores clean (review-loop.md, Metrics in a review). Judge the result against the approved scene on a sheet at game size, figures included (eye-rules.md, Scene and cover art).

## Hybrids that worked
- 3D body + code-drawn head template: readable faces at unit size, frames from the rig.
- 3D or code layout + AI material: scenes with correct composition and painted texture.
- 3D for shape + code for thin details: props and buildings with clean shafts and rails.
- Code base face + AI as a feature source (eyes, beard shapes), placed into feature boxes: portraits with identity and a shared structure.
- Owner-picked lighting in free colour at run time over palette-locked source art: the palette lock gates the source, not the lit capture.

## Layered assets
A base plus parts that vary (a face plus headwear and beard, a unit plus weapon and shield), assembled per variant.
- **Split where the shape lives.** When the parts come from 3D blocks, split them at the block level and render the assembled object; split at the image level only for flat layers (a band, a soot overlay). Image-level parts drawn over a rendered base miss occlusion and light.
- **Anchor each part to the outer surface of the layer right under it**, read from that layer's data (the hair volume, the bun), not to the skeleton or skull. Why: bases with fuller hair let hair show through a cap and pushed a headband inside the hair when parts followed the skull. A cap's front edge sits low enough to cover the band of hair under the brim.
- **A part that encloses another removes it** (a closed cap drops the bun inside), or the hidden block pokes through as stray dots (3D route, step 6).
- **Surface details stay on the layer they lie on.** A seam, a stitch or a pattern drawn on the layer above gets outlined as a separate shape and shows a dark seam line; only parts that really sit on top go on a higher layer. Detail lines (folds, ties, stitches) follow the outermost surface of all the item's parts, not the first part's: one placed on the first part was hidden by another.
- **Marks that only recolour a surface are a 2D layer.** A scar, a scratch, a bruise, soot or a tattoo changes the colour of skin pixels and has no thickness: draw it on the assembled image after the outline pass, placed from the face's landmarks (eyes, mouth), so one mark defined once lands in the right place on faces of every size and uses no part code and no render. A person's own marks (a scar, a mole) are this layer, never taken from the AI image: a scar carried through the AI chain was inked, stuck to a closed lid and cut off by a feature box.
- **Things with thickness that lie flat on a surface are cut from that surface.** A bandage, a gauze pad or a cloth patch built as its own block (a tube, a flattened disc) looks pasted on at every thickness. Take a shell of the surface under it (the skull, the jaw, the hair volume, grown outward by a small offset) and cut it with a pair of planes: it bends and takes light like the surface and fits every base. Add the shell to the block kit. Where it meets skin, the edge is the skin's darkest step (a contact shade), not an ink line, which outlines it as a separate object.
- **Write the cover order** between hand-drawn line layers and parts (which hides which): a part that sags over the face was pasted over by a hand-drawn line layer drawn later.
- **Count blocks per part before rendering.** A batch rename of parts dropped child blocks and showed only one render later; check the count against the job file first.
- **Size tiers get a table.** When the base comes in several sizes (face sizes for different screens), keep one table per tier of the measures parts read (head radius, ear position, eye spacing); parts never derive them on their own.
- **Overrides per variant.** Shared choices need a way out per person: a hair ramp tied to the outfit needs a "this person +1 step" setting, and a kit that can only add blocks cannot flatten hair onto the head (add a subtracting block).
- **Covers stay outside what they cover.** When a lower surface rises above the one meant to cover it (the skull above the hair volume), it shows through every gap of the parts on top (skin dots between the cords of a hair knot). Keep the cover outside it everywhere; the project's checker can report base pixels above the line where the cover starts.
- **Know the id pass's limit.** A colour-coded id pass has a fixed number of part codes (one kit had 26). Count the codes in use, say how many are left before planning new parts, and widen the code set before the last one is taken, not when a new part has none.
- **Cover what shows through a gap.** Stacked blocks (a ring of spheres over a collar) leave gaps where the layer below shows as specks with their own outline. Cover the exact path of that lower layer with a block of the upper part's own code (a tube under the ring), rather than growing the upper blocks. Blocks of one ring or cluster overlap by at least 1 px at render size: a 1-px gap between two spheres comes out as a lone ink dot. With an id pass, an island of one or two pixels of another part enclosed inside one part is almost always this, and the project's checker can find it from the id pass.
- **Passes after assembly see the parts.** A cleanup pass that judges an area by its size (drop dark skin patches above some size) finds the area already split by a part on top (a lock of hair across the shade under the hairline) and keeps the small remnant, which reads as a scar: run it on the base before the parts cut it, or give it the parts' mask. A jagged-edge pass (hair, fur) leaves out the features on that edge: run across a bun or a top knot, it eats it into a flame-shaped tip.
- **Temporary overlays have a no-new-colour fallback.** A wound, dirt or blush that adds a colour can push a face already at its cap over it. Give each overlay a fallback built only from colours the image already has (blood becomes the darkest skin step, a bruise drops its core and keeps its shape), and let the tool pick it when the cap would be exceeded.
- **Count the colour budget before rendering.** A face close to its cap leaves one colour or none for each worn item, and the overflow shows only after the render. Count the expected colours (the base's plus the item's) first. Give every colour reference a step count: a ramp reference with no count took three steps, and the light made a third colour on 2 px that still broke the cap (a one-colour item takes 1). An item worn by many bases has a one-step version, or borrows a colour the base already has (its coat, or the hair colour the item covers). A borrowed ramp of three steps leaves no light step for a highlight (the lit side only matched the body's half-light): borrow a four-step ramp, or drop the highlight.
- **Shared parts know the base's features.** A thin chin strap vanishes into a beard and a dark jaw line: an item with a strap has a version for bearded bases (no strap, or a thicker one). A strap over a surface stands clear of it (about 1.2 px at render size or more); a lower one sank under the cheek, and the outline drew two lines round a strip of skin. Test the empty variant too: a variant with no parts must still build (a `max()` over its parts failed on an empty list).
- **Outline and check the composite**, not each layer: the outline pass, `pixel_check.py` and the family cap run on the assembled image (per-layer outlines double in thin gaps).
- **Done means rebuilt exactly.** Before new variants, the layered pipeline rebuilds every already-approved asset pixel for pixel (the no-drift check in review-loop.md); only then do new parts ship.

## Licence chain and records
- **Allowed sources for shipped art:** your own code, renders of your own or properly licensed 3D assets, hired work with a written licence, CC assets whose terms you meet, and AI output from models or APIs with commercial terms: open weights under Apache 2.0 or SDXL OpenRAIL++ (read the use restrictions), or a paid API whose written terms grant commercial use of the output. Prefer generally available model versions: preview versions often have different terms and no indemnity.
- **Indemnity**, where a provider offers it, usually covers raw output used as delivered; edits and combination may fall outside. Read what it covers before relying on it.
- **Reference-only tools:** free chat tools, quota tools, anything whose terms are unclear, unless the owner has recorded (in the decision log, with the terms read) that a tool's output may ship. Until then their output never ships and never enters the input chain (style sample, edit base, layout) of an image that ships. If it did, regenerate the chain from a clean start.
- **Order of routes by cost:** a route already paid for (a tool included in a subscription, not billed per image) first; a per-image paid API only when that route is out of quota or its output fails. Before a paid run, say what it will cost and set a cap on calls (failed calls count toward it); on a rate limit (HTTP 429) wait (about 30 s) and retry a few times rather than retrying at once. Every file still gets its declaration, whatever the route.
- **Inputs:** never other games' art, game titles or living artists' names; never public pixel-art fine-tunes (LoRAs) with unclear training data.
- **Records:** the provenance table and a declaration sidecar per AI image ([templates/asset-provenance.md](../templates/asset-provenance.md)); small thumbnails of the AI originals in the repo as evidence, big raw files in the external store.
- **Disclosure:** Steam's content survey covers AI-generated content players see in the game and in store and marketing art; editing or pixelizing does not remove it. Declare per the store's current form; re-read before the store page opens. Some providers embed invisible watermarks; disclosure keeps you within use policies that forbid passing AI output off as human-made.
- **Secrets:** API keys outside the repo (an ignored config folder or environment), never printed in logs; log the cost of each run.
- **Model versions:** use generally available models, not preview versions (their terms and indemnity often differ).
- **Edits** start from the nearest ancestor inside the clean chain, never from a reference-only image.
- **Re-read the terms** when choosing a provider and again before the store page goes up. Other stores than Steam have their own disclosure rules: check them.
- A game may decide to keep some media human-made (for example text and music); write that in the art rules so the agent does not drift.

## Bake chain hygiene
- Raw art outside git, in a store whose path comes from an environment variable or a config file; the repo keeps scripts, baked output and thumbnails. Copy the raw store before deleting any experiment folder.
- A rebake from the recipe must match the approved files byte for byte (compare hashes). Run that check after moving or refactoring the bake chain; a palette that drifted between two copies of a tool was found this way.
- Port experiment code into the official tools by import, then prove identical output, before deleting the experiment.
- One source of truth per palette, per recipe and per fix; tools read it rather than keeping their own copy. A background fix added to the block step but not to the assembly tool made the ship step stop on every asset.
- **A defect that came back gets a test.** A hand fix that a later pass undid (a colour lost again by a line-forcing pass) needs a regression test on the case that broke, not a second hand fix.
- **Rerun from the step that changed.** A recolour (clothing) reruns only the colouring step; a reused render (the same blocks as another chain's) still gets its own job file, and a tool that cannot find a job names the job and where it looked. A tool that rewrites the whole job file still renders a subset when given job names. Ship and declare steps take the family or group to work on: run over everything, they broke old groups as soon as a new, unfinished entry was added.
- **Check a registry edited by hand.** A tool that adds entries but cannot remove them means removals by hand: load the file back afterwards and check for a trailing comma and duplicate names (most JSON readers keep the last duplicate without a word).
- **Pin approved outputs.** Keep a list of approved files (path and hash); the chain's copy and declaration steps skip pinned files, or stop when a rerun would change one. Rerunning a whole chain silently replaced approved faces with fresh, unapproved ones.
- **A candidate mode.** One command runs a candidate through the full chain into a scratch folder, so a sheet shows candidates as they would ship. Review and fix scripts write to their own output, never over the raw store.
- **Paths are parameters.** The bake chain takes its output folder (`--out`) and the project's checkers take the files or folders to check, so a trial bake and a scratch variant go through the same code as the real art. Why: a chain with a fixed output folder could not bake a trial, and a checker that read only the art folder had to be patched by hand for every variant.
- **Placement functions name their coordinate frame** (canvas or local to the object) in the name or docstring, and one placement is checked in a capture. Two functions in one library that silently took different frames put objects in the wrong place.
- **Layer order decides the result.** A global pass (brighten, tint, a meadow light) also lifts whatever was drawn before it: draw raised objects after it, or give the pass a mask. Check the order whenever a layer is added.
- **Notes in registry files go under `_` keys; every other unknown key is an error.** In a JSON file whose every key a script reads as a name (an image, a part, a prop), keys starting with `_` are reserved for notes (why a value was approved, when) and every reader skips them; otherwise the reason for a locked value has nowhere to live. Any other key a reader does not know stops it with the file, the key's path and the known keys. Why: a shape key written one level too high (next to a part's parameter object instead of inside it) was silently ignored and the part rendered with defaults. `pixel_check.py` skips `_` keys in `pixel_art` and its rules and stops (exit 2) on any other unknown key, including a key placed in a rule that only the top level takes.
