---
name: gd-pixel-art
description: Makes and reviews pixel art drawn by an AI agent (units, tiles, props, buildings, portraits, effects, scenes) by code, 3D render, AI image or a mix, brought onto one grid and palette - route per asset family, what to lock before drawing, eye rules, pixel_check.py, lettered comparison sheets with compare_sheet.py, owner sign-off with a stop rule, AI licence records. Use when the user asks to draw, generate, pixelize, fix or review sprites or pixel art, says the source art looks blurry, noisy, floating or mismatched, must pick between variants, or wants AI images in game art (any language). Not for shader recolors or runtime blur (gd-shaders), art direction, or screen UX.
---

# GD Pixel Art — make it, check it, let the owner choose

This skill is for a team where an AI agent produces most of the pixel art and a human owner decides what ships. The expensive mistakes in that setup are rarely "the agent cannot draw". They are: assets that each look fine and do not belong together, art judged in a still or at one size, a step of the pipeline forgotten, approved art bent to satisfy a number, and owner questions the owner cannot answer. The workflows below exist to stop those.

Two rules sit above everything else:
- **The owner's eye is final; metrics are guards.** A checker catches regressions and broken grids. It does not approve art: a cleanliness metric once scored a blotchy downscale *better* than a proper pixel-fix. A check that measured nothing is not a pass.
- **Consistency across the whole screen beats the beauty of one asset.** Owners reject "pretty, but from another game" far more often than "plain".

## Sources of truth (read first)
- The art rules: art bible or style guide, `DECISIONS.md` entries on art, the approved comparison sheets they cite. Grid, palette, zoom and outline rules there **win** over any default here.
- The approved siblings: for any new asset, the already-approved assets of the same family and of the families next to it on screen. Read their recipe (route, shading steps, outline, colour count) before drawing.
- The `pixel_art` object in the game's `docs/design/gd.config.json`: what `pixel_check.py` enforces. The palette file there is shared with `shader_audit.py` from `gd-shaders`.
- The bake scripts and the raw-art store: what already exists. Look before starting a round; re-inventing a step that a script already does (or skipping it) is the most common silent regression.

## Tools
`<skill_dir>` is the directory containing this skill. Every flag, more examples and a starting `pixel_art` config: [references/tools.md](references/tools.md).
```bash
python -I <skill_dir>/scripts/pixel_check.py art/units/ art/props/hut.png   # grid, alpha, colours, orphans
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/sheet.png now.png a.png b.png --zoom 1,2,3 --caption "A=current"   # lettered sheet
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/diff.png old.png new.png --diff   # what changed, where
```
- `pixel_check.py` problems (exit 1): `non-uniform-grid`, `partial-alpha`, `too-many-colors`, `frame-size`, `not-measured` (nothing opaque to check); `orphans` and `background-inside` (a shade equal to the family's background colour reads as a hole) are notes (fail only with `--strict`). Caps come from `rules` per path in the `pixel_art` config, so check a scratch variant with `--match-as <family folder>/` (exit 2 when it matches no rule); skip HUD in captures with `--ignore-box`.
- What it cannot see: a blotchy downscale that already sits at 1:1, wrong shading, wrong scale, floating objects, anything in motion. Palette conformance is not checked here: use `shader_audit.py --images` from `gd-shaders`.
- `compare_sheet.py` exits 1 when two options differ in under 1 % of their pixels (a near-twin is not a choice; for a change in one small feature, `--crop` to the box it names). Captions go in the owner's language. Grids of states (`--cols`), motion strips (`--strip`), reference columns (`--ref`), crops and the foot-line check (`--keep-rows`) are in the reference.

## When not to use
- Recolors, faction colours, unit states, time of day by shader, palette remaps, blurry filtering in the engine → `gd-shaders`. This skill makes the source art those shaders multiply.
- Choosing the art direction, or avoiding the genre's default look → `gd-originality`; this skill starts once the direction is chosen.
- Whether a state, marker or HUD element reads for the player (colour-only cues, contrast, clutter) → `gd-ux-audit`.
- How many assets the game needs, art budget, what to cut → `/gd-production-plan`.
- Testing a visual direction with players → `gd-prototype`, then `/gd-playtest`.
- Store page, capsule tests with strangers, the store's content survey as a launch task → `/gd-go-to-market`; this skill keeps the per-asset records that survey needs.
- Painted, vector or 3D-shipped art: the review loop (sections 6-7) still applies; the grid rules do not.

## 1. Pick the route per asset family

Every route is open; choose per family **by a small experiment on one real asset, compared on a sheet**, not by assumption. Hybrids often win.

| Route | Strong for | Weak for | Must add |
|---|---|---|---|
| **Code** (drawn by a script from rules, or hand-drawn character grids) | ground, terrain, tiles, simple or hero props, overlays, effects, thin details | faces, named characters, cover art, organic shapes at large size | a shading recipe shared by the family, colour caps, a protected list for hand grids |
| **3D render → pixel** | units with many frames, buildings, anything that must hold one camera angle | thin details (they break up), small faces | oblique camera fixed for the game, id and shade passes, tiers by percentile, fixes for render faults |
| **AI image → pixel** | portraits, scene and cover art, material painted over a layout | many assets that must match, exact sizes, animation frames | licence chain, pixel fixer, palette lock by zone, declaration |
| **Hybrid** | 3D or code for shape and layout, AI for material; 3D for shape, code for thin details | — | one owner of each layer; see `references/routes.md` |
| **Hybrid frame** (animated units: rig passes + AI keyframes spread by UV) | units with many frames that must look hand-painted and stay identical frame to frame | one-off stills | trace-and-polish keyframes, stamps for rigid parts, honest flicker metrics: [animated-units.md](references/animated-units.md) |
| **Layered asset** (base + worn or held parts: face + headwear, unit + weapon) | many variants from shared bases | parts that ignore the layer under them | split at the 3D block level when there are blocks, outline and check the composite: [routes.md](references/routes.md#layered-assets) |

Before excluding a route ("AI cannot do pixel art", "3D looks plastic"), try it once on one asset. Before shipping a route, confirm its licence. Details, steps per route and failure modes: [references/routes.md](references/routes.md).

## 2. Workflow A — plan (lock before drawing)
**First, is it reachable in game?** Before drawing an asset or a state, find where the game shows it (the code path or data that selects it, the scene it appears in). If nothing shows it, raise that with the owner first: art was drawn for a state the game never reached.

**Then, what is already decided?** List the art decisions in force for the family and its neighbours on screen: approvals, rejections (an asset the owner just turned down), and decisions made in a parallel round or session. Why: an agent reused an object the owner had rejected that day and drew continuous smoke where clustered puffs had been approved.

**Derived asset** (a new state or variant of an approved asset: damaged, burning, open, lit, a recolor that must be drawn): skip the locks below. It inherits the parent's ruler, grid, palette, light, cap and scope, outline, contact rule and recipe. Write down only what changes (which rows, which parts, which frames and effects), what must stay pixel for pixel (canvas size, anchor, foot line, outline at the base: check with `compare_sheet.py --keep-rows`), and whether any lock does not fit (then ask). A replacement covers the whole area of what it replaces (no old edge left showing). When a scene or palette has a colour budget, count the slots still free before drawing and say so in the plan: a full budget changes the plan.

For a new asset or family, lock:
1. **Scale ruler and camera.** Pick one person height in art pixels and one camera angle; measure every object against them before drawing. Doors at least 0.7 of a person; tall buildings compressed linearly (about 0.5 of true height is a starting point), never by a square-root curve (stacked parts stop adding up); big objects may span several tiles; projectiles sized to people. Wrong scale was one of the most repeated rejections.
2. **Grid and zoom.** Art pixel size, and the whole-number zoom for each target resolution. One art pixel is at least 2 screen pixels. Fix every target resolution now; every review shows all of them. The zoom can differ per scene or board size at one resolution (x3 for a small board, x2 for a large one): list it per scene and state it on every sheet and capture.
3. **Palette and light.** Shared palette (192 colours or fewer is a starting point), shade steps per material (4: light, face, dark, recess; one more for metal), one light direction (top-left is common), shadow the opposite way. When time of day changes sun direction, bake directional sun variants plus an unlit (never pre-darkened) night variant instead of one fixed sun or small-size normal maps: [references/lighting-variants.md](references/lighting-variants.md).
4. **Colour caps per family and their scope** (whole image, per tile, per frame of a strip) as `pixel_art.rules` in `gd.config.json` (the defaults below are a starting point, tune per game).
5. **Outline rule per family**, chosen by the owner from a sheet: for example half-ink for units and props, colour outline (the darkest step of the neighbouring ramp) for trees and rocks, a 2-px ink outline for portraits.
6. **Ground contact rule** (section 4) and how shadows are made: baked into the ground, or cast by the engine, never both for one object.
7. **The reference asset per family**: the approved asset new ones must match.

| Family (starting points) | Colour cap | Notes |
|---|---|---|
| Person / foot unit | 26 per sprite | leaders taller or broader than rank and file |
| Named hero | 28 | own silhouette mark |
| Mounted unit | 30 | mount coat is not a faction cue |
| Ground tile | 12 per tile | record named exceptions (junctions, banks) |
| Portrait | 8-14 for the face | front-facing reads better than 3/4 at 64 px |
| Effect frame | 12 per frame | `frame_width` or `frames` in its rule; orphan exception for sparks |
| Orphan ceiling | measured value + 1 | a guard against regressions, not a certificate |

## 3. Workflow B — make
1. Follow the route's steps (references/routes.md) and the existing bake scripts. Missing a step that exists (the pixel fixer for AI images is the classic) produced the worst-looking round of the whole campaign. Before fixing pixels the owner criticised, find **every** file that draws them: an effect can live in its own strip and again baked into a composite. Trace back from the file that ships (which table, override or later step picks it), not forward from the function with the right name: a prop can have two or three drawing sources where the last one wins.
2. Work at art resolution: draw, light, rotate and composite on the art grid, then scale by a whole number with nearest filtering. Light computed at screen resolution and then snapped breaks the grid.
3. Keep alpha 0 or 255. Fades are dither or removing pixels, not alpha.
4. Shade with the family's recipe (same steps, same light, same brightness band as the approved sibling). A second shading recipe in the same screen reads as a second art set.
5. Animation: set the key poses from numbers read off real references first (`gd-pose-ref`), not from memory. Bake every frame from a skeleton or rig at bake time; no runtime interpolation, no rotating pre-baked pixel pieces in the engine (both break the grid and flicker). Bake the light per frame. One facing plus a horizontal flip, anchors on whole pixels. Outline the composed figure, not each layer. Units that need painted quality across many frames: the hybrid frame route ([references/animated-units.md](references/animated-units.md)). Frame budget and timing: [references/eye-rules.md](references/eye-rules.md).
6. Make the bake reproducible: script, inputs, seed. Raw art (renders, AI originals) lives outside git; the repo keeps the scripts, the baked output and small thumbnails. Approved outputs are pinned so a rerun of the chain cannot overwrite them; candidates run through the chain into a scratch folder; global passes (brighten, tint) run before the layers they must not touch: [references/routes.md](references/routes.md#bake-chain-hygiene).
7. Revising a version the owner already likes: change only what they marked, on that version, never a rebuild from raw; write the result to a new folder and prove with `--diff` that nothing else moved ([review-loop.md](references/review-loop.md#revising-an-approved-version)).
8. File it so it can be found and reused: name by the game's one pattern, look it up by id in a catalog instead of joining folder and name in code, and build large scenes from loose pieces that each have their own picture (only a separate picture can move or serve a second scene). Renaming in bulk or clearing out old art breaks games silently; follow the steps in [references/asset-library.md](references/asset-library.md).
9. Temporary assets (placeholders, art from tools without a clean licence) are marked as temporary in their file or folder name and in the provenance table, and a check keeps them out of release builds.

On screen, the pixel grid has to survive the engine too (check in captures, fix with `gd-shaders` when filtering is the cause):
- Sprites and the camera snap to whole screen pixels at the current zoom; one art pixel is at least 2 screen pixels.
- Movement is fast and even: one step under a second, linear, never a slow creep (slow sub-pixel motion makes pixels jump out of rhythm).
- Text and numbers live on a UI layer at screen resolution, placed from the art position, never drawn into the pixel layer; keep them off the units they label.
- Fog, vignettes and darkening layers never cover the places where units and buildings stand.

## 4. Eye rules that cost the most rework
The full set by family (ground, vegetation, buildings and props, units and animation, portraits, effects and lighting, scene and cover art, whole-screen composite) is in [references/eye-rules.md](references/eye-rules.md). The ones that came back most often:
- **Touch the ground.** Shadow height follows each column's real foot line; a 2-3 step dark contact shadow under feet, props and walls; no outline along the ground-contact edge; ~1-px turf sink and irregular grass overlap on small props; shared sun vector across trees and props; no ellipse "rug" under buildings ([eye-rules.md](references/eye-rules.md#grounding-props)).
- **Same voice.** A new asset matches its approved siblings' shading steps, outline, brightness band and detail level. Too much detail is a common rejection: give "just enough to tell apart".
- **No regular repetition.** Bushes in clusters, not rows; fields as curved plots, not one square per tile.
- **Parts read as what they are.** Check faces and small props at x4-x6: a beard that became a rectangle, a sweat drop that reads as a pimple, a half-face shadow that reads as a scar, a torch that floats instead of sitting in a fist.
- **State changes keep identity.** A hit flash is white inside the outline and keeps the ink outline; a damaged or burning state keeps the parent's size, anchor and foot line.
- **The board obeys its own rules.** A path must not lead to a "hidden" spot; scenery must not imply cover that the rules do not give.
- **Overlays are art too.** UI marks, grids and hatching were the biggest source of screen noise; show them only where needed and keep them out of the lighting pass.

## 5. Workflow C — self-check before showing anything
1. Run `pixel_check.py` on the changed art (and on captures with `--scale` set to the zoom). Fix problems; decide every note. Run the project's own art checkers on the variants too, wherever they sit, and again after every small fix before handing over; if a checker only reads the game's art folder and cannot be pointed at a scratch folder, say so in the report (`pixel_check.py --match-as` still applies the family's rules).
2. For a palette-locked game run `shader_audit.py --images` (from `gd-shaders`) on the source art.
3. Capture the asset **in the engine, in its real scene, in the exact season and time of day under review, at every target resolution** (stamp capture parameters on the sheet), and in motion when it moves (a short clip or a frame strip at real timing). Stills of moving effects mislead both ways. Confirm a newly placed object really shows: layers hidden by conditions (far or margin layers, a capture mode that hides them) drop it without an error.
4. Look at it alone and in composite, at 1x and at x4-x6, and in greyscale when factions or states must be told apart.
5. Walk the eye checklist of its family in `references/eye-rules.md` (derived states: also its "Derived states" list).
6. Once new art is wired into the game (new files the engine loads, new states or frames), run the project's **full** test suite once, at the hand-off (the affected tests are enough while iterating), not only the art checks: new art switches code paths and can break tests elsewhere.
7. For art a player will look at closely (units, portraits, scenes), have a fresh agent that did not make it critique it before the owner sees it, two rounds at most: [review-loop.md](references/review-loop.md#fresh-reviewer-before-the-owner). Skip it for a one-spot fix.
8. Write down what is still weak. Never call art "good" or "done": say "passes the checker" and ask.

### Reviewing images (yours or someone else's)
Reviewers, human or AI, invent defects, judge two versions backwards, and name symptoms instead of causes. Every review follows these steps (details and the findings format: [references/review-loop.md](references/review-loop.md#reviewing-images)):
1. **Baseline first.** An image the owner marked approved or current is the baseline: differences from it are questions to the owner, not defects.
2. **Two versions of one asset: diff before judging.** Run `compare_sheet.py sheet.png old.png new.png --diff` and review only what changed (share and box are printed). For captures, `--crop` to the object and freeze animation first, or the diff measures the scene and random frames. A feature both versions share cannot be the reason to prefer one; never praise in one version what you fault in the other. "Same" or "different" is decided by the numbers, never by looking at a scaled-down sheet: a model saw differences where 0 pixels differed. A changed bake chain gets the no-drift check ([review-loop.md](references/review-loop.md#no-drift-check)).
3. **Causes before symptoms.** Run `pixel_check.py` on every image under review (`--scale` for captures) and report grid, alpha and colour-count problems first; "speckle" or "orphans" on an image with a broken grid is the grid problem.
4. **Point to it or drop it.** Every claimed defect gives its location (x,y or a named region) and is checked on a zoomed crop (x4-x6) before it is reported.
5. **Blocking or watch.** Anything that reads as a different object (a scar, a blemish, a hole, a floating object, a wrong size against a person), a broken grid or a family-voice break is blocking, never a watch item.
6. **"No blocking issue" is a valid, expected answer.** Approved art should pass; a review that always finds something is miscalibrated.

## 6. Workflow D — show the owner
1. Build a sheet with `compare_sheet.py`: the current version as the first column when there is one, then 2-4 options that really differ, with `--diff` so the owner sees exactly what each option changed. States of several assets: one grid (`--cols`). Same background for all; the game's ground colour is a good second background.
2. Add the in-engine captures at every target resolution (crops can go on the same sheet with `--append`), and a clip for anything that moves (a `--strip` contact sheet helps review frames; it does not replace the clip). An effect on its base asset is judged in the engine capture, at its real anchor. **The skill has no composite tool:** a still of a strip placed on its base asset must come from the project's own bake or preview script, using the anchor data the engine reads.
3. Under each letter give one plain line, in the owner's language, of what is different ("darker roof, no grass strip"), on the sheet with `--caption` and in the message, and the measured numbers if they help, stating how they were measured.
4. Ask one plain-language question per topic, at most 4 per round, recommendation first with the reason. Never use internal codes (`v3b`, `H/K`, a rule number) without saying what they look like.
5. Say what is still weak and what is not on the sheet.
6. **Where sheets live:** a git-ignored scratch folder per round (for example `.tmp-<round>/`, or the folder the art rules name), one subfolder per agent when several share it, never committed. Only the sheet a decision cites is copied into the project's approved-sheets folder, if it keeps one, when the decision is recorded.

The message template: [templates/art-review-request.md](templates/art-review-request.md). Sheet rules, the stop rule and how to read the owner's answers: [references/review-loop.md](references/review-loop.md).

**Handing art work to another agent** (a subagent, a parallel session, a headless agent CLI): the brief (base commit, absolute paths), permissions and shell hygiene for non-interactive runs, scripted calls, and how to review what comes back: [references/delegating.md](references/delegating.md).

What owners' words usually point to (check before changing anything):

| The owner says | Usually means | Look first at |
|---|---|---|
| "Looks fake", "pasted on" | consistency or contact, not missing detail | scale ruler, contact shadow, the sibling's shading recipe |
| "Floats" | no ground contact | per-column foot line, contact shadow, grass at the base |
| "Out of place", "from another game" | a second voice on screen | brightness band, outline, colour count against the sibling |
| "Too detailed", "busy", "noisy" | too many colours or features, or overlay noise | colour cap, single pixels, UI overlays on every tile |
| "Too crude", "flat" | missing depth cues | overlap, value steps by distance, contact shadows, before adding detail |
| "Blurry", "blotchy" | the grid broke | `pixel_check.py`, the pixel fixer step, filtering and zoom in the engine |
| "Looks like a scar / pimple / rocket" | a part reads as something else | that part at x4-x6, its shade step, its size against the ruler |

## 7. Workflow E — after approval
1. Freeze: the approved output, the recipe (route, script, inputs, settings) and the sheet it came from.
2. Record the decision (options, the pick, the reason, what it overturns) in the game's decision log, and tighten the guard: per-family cap and orphan ceiling = measured value + 1 in `pixel_art.rules`.
3. Rebake from the recipe and compare byte for byte (hash) with the approved file. Do the same whenever the bake chain moves or is refactored.
4. Update the provenance table and, for AI-made art, the declaration sidecar: [templates/asset-provenance.md](templates/asset-provenance.md).
5. Package the method into a reusable skill only after the owner approves the result; record steps, thresholds and failure modes, nothing game-specific. Every agent keeps a friction log while it works (where the skill was missing, wrong or slow, and what got past it): [templates/friction-log.md](templates/friction-log.md).

## 8. AI images: licence chain and disclosure
Hard rules (the full chain, cost order and records: [references/routes.md](references/routes.md#licence-chain-and-records); steps of the AI route and its pixel fixer: [references/routes.md](references/routes.md)):
- Ship only output of models or APIs whose terms allow commercial use (Apache 2.0, SDXL OpenRAIL++, or a paid API with written commercial terms). Free chat and quota tools are reference only until the owner records that their output may ship; nothing outside that clean chain enters the input of a shipped image.
- Never put other games' art, game titles or living artists' names into prompts or reference inputs.
- A declaration sidecar per AI image and a current provenance table; the store's AI content survey covers in-game and store art, and pixelizing does not remove the duty to declare.

## 9. The agent's own anti-patterns
| Anti-pattern | Instead |
|---|---|
| Approving its own art ("looks good") | "Passes the checker; still weak: …" and ask the owner |
| One screenshot at one resolution | Captures at every target resolution, in the real scene |
| Judging motion from stills | A clip or frame strip at real timing |
| Forgetting an existing pipeline step (pixel fixer, outline pass, palette lock) | Read the bake scripts and the route checklist before each round |
| Bending approved art to pass a metric | Change the world (add shade, forest, contrast elsewhere) or question the metric |
| Tuning the runtime light when the glow is baked into the art | Try the light at 1.0, 0.6 and 0.4 first; if the look barely changes, fix the self-lit layer |
| Half-applying wiring that is out of scope or was refused | Show the measured effect without it and name the exact change needed |
| Asking with internal codes | Describe what the owner sees; letters on the sheet |
| Options that barely differ | 2-4 options with one real difference each; `compare_sheet.py` flags near twins |
| Exploring without a stop rule | Count decisions against detail tweaks each round (review-loop.md) |
| Excluding a route by assumption | One-asset experiment on a sheet |
| Using art whose licence was not checked | Licence chain first; temporary marking otherwise |
| Drawing a state or asset the game never shows | Find the code path that shows it first; none found, ask the owner |
| A derived state that moves the parent's foot line, outline or size | Inherit the parent's locks; `--keep-rows` against the approved state |
| Silently tuning the checker until art passes | Keep the failure visible; change a threshold only with a recorded reason |
| Hallucinated defect (a pixel, tear or mark that is not there) | Give x,y, check it on an x4-x6 crop; no location, no finding |
| Reusing an asset or look the owner rejected | List the decisions in force (approvals and rejections) before drawing |
| Critiquing shared features, or calling two images same or different by eye | `--diff` first: the changed pixel count decides; judge only the changed region |
| Verdict inverted between versions (shipping the old one, praising its flaw) | Diff, name which version has the flaw at which location, then decide |
| Naming the symptom (speckle, noise), not the cause | `pixel_check.py` first; report grid, alpha, colours before symptoms |
| A blocking flaw filed as a watch item | Reads as another object, broken grid, wrong scale: blocking |
| Pre-darkening a night sprite (double-darkened under night ambient) | Draw night unlit at normal brightness; add a runtime-ambient simulation row on the sheet |
| Outlining the ground-contact edge of a prop or tree | Leave the base unoutlined; ground with a 2-3 step contact shadow, earth-blended base edge and irregular grass |
| AI repainting every animation strip, or patching frames one by one in code | AI paints a few keyframes per motion; UV, sockets and stamps carry them to every frame ([animated-units.md](references/animated-units.md)) |
| Trusting exit code 0 from a scripted/headless CLI call | Pass absolute config paths (`--settings`) and check the log and output files |

## Report format
```
Pixel art — <family / asset> (<route>, round <n>)
Checker: <problems> problems · <notes> notes · worst: <file> <code>
Diff vs baseline: <changed % · box> | none
Findings: blocking <defect @ x,y> | none · watch <defect @ x,y> | none
Captures: <resolutions> · motion: <clip | not moving>
Eye checklist: <passed items> · still weak: <list>
Sheet: <path> · options: <letters and one-line differences>
Question for the owner: <plain language> · recommendation: <letter, why>
Next: <one step>
```

## Principles
- **The eye decides, the checker guards.** Metrics block regressions; they never approve art.
- **One world.** One scale ruler, one camera, one light, one palette, one shading recipe per family.
- **Judge where the player sees it:** in the engine, in composite, at real size, in motion, at every target resolution.
- **Change the world, not the approved art,** to fix a screen-level problem.
- **Stop exploring when rounds only fix details;** build for real and fix in place.
- **Every shipped pixel has a known origin and licence.**
