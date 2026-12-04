---
name: gd-pixel-art
description: Makes and reviews pixel art when an AI agent does the drawing — units, tiles, trees, buildings, props, portraits, effects and lighting, scene and cover art — by code, 3D render, AI image or a mix, always brought onto one pixel grid and palette. Plans the route per asset family and what to lock before drawing (scale ruler, camera, palette, colour caps, outlines, ground contact), lists the eye rules that cost the most rework, checks images with pixel_check.py (whole-pixel grid, semi-transparent pixels, colour caps, orphan pixels), builds lettered comparison sheets with compare_sheet.py, runs owner sign-off with a stop rule, and keeps licence and disclosure records for AI art. Use when the user asks to draw, generate, pixelize, fix or review pixel art or sprites, says art looks blurry, noisy, floating, pasted on, mismatched or too detailed, must choose between art variants, or wants AI images in game art (in any language). Not for shaders and palette remaps, picking the art direction, or screen UX.
---

# GD Pixel Art — make it, check it, let the owner choose

This skill is for a team where an AI agent produces most of the pixel art and a human owner decides what ships. The expensive mistakes in that setup are rarely "the agent cannot draw". They are: assets that each look fine and do not belong together, art judged in a still or at one size, a step of the pipeline forgotten, approved art bent to satisfy a number, and owner questions the owner cannot answer. The workflows below exist to stop those.

Two rules sit above everything else:
- **The owner's eye is final; metrics are guards.** A checker catches regressions and broken grids. It does not approve art. In one review a cleanliness metric scored a blotchy downscale *better* than a proper pixel-fix (0.5 against 4.5 orphan pixels per thousand) because the blotches were large and clean. The eye saw it at once.
- **Consistency across the whole screen beats the beauty of one asset.** Owners reject "pretty, but from another game" far more often than "plain".

## Sources of truth (read first)
- The art rules: art bible or style guide, `DECISIONS.md` entries on art, the approved comparison sheets they cite. Grid, palette, zoom and outline rules there **win** over any default here.
- The approved siblings: for any new asset, the already-approved assets of the same family and of the families next to it on screen. Read their recipe (route, shading steps, outline, colour count) before drawing.
- The `pixel_art` object in the game's `docs/design/gd.config.json`: what `pixel_check.py` enforces. The palette file there is shared with `shader_audit.py` from `gd-shaders`.
- The bake scripts and the raw-art store: what already exists. Look before starting a round; re-inventing a step that a script already does (or skipping it) is the most common silent regression.

## Tools
`<skill_dir>` is the directory containing this skill.
```bash
python -I <skill_dir>/scripts/pixel_check.py art/units/ art/props/hut.png   # grid, alpha, colours, orphans
python -I <skill_dir>/scripts/pixel_check.py shots/ --scale 3 --ignore-box 0,0,399,59 --json   # captures, HUD skipped
python -I <skill_dir>/scripts/pixel_check.py .tmp-r3/b/ --match-as art/portraits/   # scratch variants, family rules
python -I <skill_dir>/scripts/pixel_check.py effects/fire.png --max-colors 12 --frame-width 24   # per frame
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/sheet.png now.png a.png b.png --zoom 1,2,3 \
    --caption "A=current" --caption "B=darker roof, no grass strip"   # captions in the owner's language
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/diff.png old.png new.png --diff        # what changed, where
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/d.png old_cap.png new_cap.png --diff --crop 300,200,363,263
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/q1.png now.png a.png b.png --diff \n    --ref sibling.png:sib --append crop_1080.png:1080 --append crop_800.png:800   # one sheet per question
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/states.png hut.png hut_fire.png hut_ash.png \
    barn.png barn_fire.png barn_ash.png --cols 3 --row-labels hut,barn --diff --keep-rows 2   # assets x states
python -I <skill_dir>/scripts/compare_sheet.py .tmp-r3/motion.png fire.png smoke.png --strip 24 --zoom 4
```
- `pixel_check.py` takes one or more files or folders (one merged report). Problems (exit 1): `non-uniform-grid` (mixed pixel sizes from a non-integer resize, an AI image never put through a pixel fixer, blur or sub-pixel movement in a capture, or a grid that does not match `--scale`), `partial-alpha` (semi-transparent pixels), `too-many-colors` (over the cap), `frame-size` (a strip that is not a whole number of frames). Notes (exit 1 only with `--strict`): `orphans` (single pixels with no same-colour neighbour, per thousand), `too-many-colors` with no cap set (over 256 colours at 1:1 usually means smoothing or an unreduced AI image or render).
- Configuration: the `pixel_art` object (`scale`, `max_colors`, `tile`, `frame_width`, `frames`, `tolerance`, `max_bad_cells`, `orphan_permille`, `allow_partial_alpha`, `ignore_boxes`, `exclude`, and `rules` per path pattern so each family gets its own cap). Rules match by path, so a variant in a scratch folder silently gets the defaults: check it with `--match-as <family folder>/`; every report names the rule that matched. `--ignore-box` (or `ignore_boxes`) skips UI text, HUD and debug overlays in captures. **Cap scope:** with no `tile` or frame key a cap covers the whole image, so a strip's frames share one cap; `tile` caps each square tile; `frame_width` or `frames` caps each frame of a horizontal strip. The art rules say which scope each family's cap means. The docstring lists every key and how the grid is found.
- What it cannot see: a blotchy downscale that already sits at 1:1, wrong shading, wrong scale, floating objects, anything in motion. Palette conformance is not checked here: use `shader_audit.py --images` from `gd-shaders`.
- `compare_sheet.py` writes one PNG. Default: options as columns, whole-number zooms as rows (nearest neighbour), a big letter under each column. `--cols N`: a grid, one asset per row, N states per row (images given row by row, approved state first). `--strip W`: a motion contact sheet, one strip per row cut into frames W art pixels wide (frame edges, colour and anchor drift; not timing). Labels (`--labels`, `--row-labels`) are 1-4 characters of A-Z, 0-9 and `-` (a bitmap font); `--caption LABEL=TEXT` puts a line in any language under a column (TrueType font: `--font`, or a common system font). `--crop X0,Y0,X1,Y1` cuts every compared image first, so diff shares and near-twin checks measure the object, not a large capture around it. `--json` gives each column's x and row's y range on the sheet. `--ref IMG[:LABEL]` adds a reference column (an approved sibling) that is never diffed, checked or counted; `--append IMG[:LABEL]` adds a row at x1 under the sheet (engine capture crops), shown only. Exit 1 when two options, or two states in a row, differ in under 1 % of their pixels; a note over 4 options (the baseline and references do not count). `--diff`: against the first image (of each row) a magenta mask row, and each image's changed share and bounding box, in text and `--json`. `--keep-rows N`: every image keeps the baseline's size, foot line and the N-1 rows above it, or `bottom-rows-changed`.

A starting configuration (every value is a starting point, tune per game; the first matching rule wins):
```json
{
  "pixel_art": {
    "exclude": ["*raw/*", "*temp/*"],
    "rules": [
      {"match": "*units/heroes/*", "max_colors": 28},
      {"match": "*units/*", "max_colors": 26},
      {"match": "*tiles/*", "max_colors": 12, "tile": 32},
      {"match": "*portraits/*", "max_colors": 14},
      {"match": "*effects/*", "max_colors": 12, "orphan_permille": 200},
      {"match": "*shadows/*", "allow_partial_alpha": true},
      {"match": "*captures/*", "scale": 3, "max_bad_cells": 4}
    ]
  }
}
```
Once a family is approved, set its `orphan_permille` to the measured value + 1 so regressions show.

## When not to use
- Recolors, faction colours, unit states, time of day by shader, palette remaps, blurry filtering in the engine → `gd-shaders`. This skill makes the source art those shaders multiply.
- Choosing the art direction, or avoiding the genre's default look → `gd-originality`; this skill starts once the direction is chosen.
- Whether a state, marker or HUD element reads for the player (colour-only cues, contrast, clutter) → `gd-ux-audit`.
- How many assets the game needs, art budget, what to cut → `gd-production-plan`.
- Testing a visual direction with players → `gd-prototype`, then `gd-playtest`.
- Store page, capsule tests with strangers, the store's content survey as a launch task → `gd-go-to-market`; this skill keeps the per-asset records that survey needs.
- Painted, vector or 3D-shipped art: the review loop (sections 6-7) still applies; the grid rules do not.

## 1. Pick the route per asset family

Every route is open; choose per family **by a small experiment on one real asset, compared on a sheet**, not by assumption. Hybrids often win.

| Route | Strong for | Weak for | Must add |
|---|---|---|---|
| **Code** (drawn by a script from rules) | ground, terrain, tiles, simple props, overlays, effects, thin details | faces, named characters, cover art, organic shapes at large size | a shading recipe shared by the family, colour caps |
| **3D render → pixel** | units with many frames, buildings, anything that must hold one camera angle | thin details (they break up), small faces | oblique camera fixed for the game, id and shade passes, tiers by percentile, fixes for render faults |
| **AI image → pixel** | portraits, scene and cover art, material painted over a layout | many assets that must match, exact sizes, animation frames | licence chain, pixel fixer, palette lock by zone, declaration |
| **Hybrid** | 3D or code for shape and layout, AI for material; 3D for shape, code for thin details | — | one owner of each layer; see `references/routes.md` |
| **Layered asset** (base + worn or held parts: face + headwear, unit + weapon) | many variants from shared bases | parts that ignore the layer under them | split at the 3D block level when there are blocks, outline and check the composite: [routes.md](references/routes.md#layered-assets) |

Before excluding a route ("AI cannot do pixel art", "3D looks plastic"), try it once on one asset. Before shipping a route, confirm its licence. Details, steps per route and failure modes: [references/routes.md](references/routes.md).

## 2. Workflow A — plan (lock before drawing)
**First, is it reachable in game?** Before drawing an asset or a state, find where the game shows it (the code path or data that selects it, the scene it appears in). If nothing shows it, raise that with the owner first: art was drawn for a state the game never reached.

**Then, what is already decided?** List the art decisions in force for the family and its neighbours on screen: approvals, rejections (an asset the owner just turned down), and decisions made in a parallel round or session. Why: an agent reused an object the owner had rejected that day and drew continuous smoke where clustered puffs had been approved.

**Derived asset** (a new state or variant of an approved asset: damaged, burning, open, lit, a recolor that must be drawn): skip the locks below. It inherits the parent's ruler, grid, palette, light, cap and scope, outline, contact rule and recipe. Write down only what changes (which rows, which parts, which frames and effects), what must stay pixel for pixel (canvas size, anchor, foot line, outline at the base: check with `compare_sheet.py --keep-rows`), and whether any lock does not fit (then ask). A replacement covers the whole area of what it replaces (no old edge left showing). When a scene or palette has a colour budget, count the slots still free before drawing and say so in the plan: a full budget changes the plan.

For a new asset or family, lock:
1. **Scale ruler and camera.** Pick one person height in art pixels and one camera angle; measure every object against them before drawing. Doors at least 0.7 of a person; tall buildings compressed linearly (about 0.5 of true height is a starting point), never by a square-root curve (stacked parts stop adding up); big objects may span several tiles; projectiles sized to people. Wrong scale was one of the most repeated rejections.
2. **Grid and zoom.** Art pixel size, and the whole-number zoom for each target resolution. One art pixel is at least 2 screen pixels. Fix every target resolution now; every review shows all of them. The zoom can differ per scene or board size at one resolution (x3 for a small board, x2 for a large one): list it per scene and state it on every sheet and capture.
3. **Palette and light.** Shared palette (192 colours or fewer is a starting point), shade steps per material (4: light, face, dark, recess; one more for metal), one light direction (top-left is common), shadow the opposite way.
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
5. Animation: bake every frame from a skeleton or rig at bake time; no runtime interpolation, no rotating pre-baked pixel pieces in the engine (both break the grid and flicker). Bake the light per frame. One facing plus a horizontal flip, anchors on whole pixels. Outline the composed figure, not each layer. Frame budget and timing: [references/eye-rules.md](references/eye-rules.md).
6. Make the bake reproducible: script, inputs, seed. Raw art (renders, AI originals) lives outside git; the repo keeps the scripts, the baked output and small thumbnails. Approved outputs are pinned so a rerun of the chain cannot overwrite them; candidates run through the chain into a scratch folder; global passes (brighten, tint) run before the layers they must not touch: [references/routes.md](references/routes.md#bake-chain-hygiene).
7. Temporary assets (placeholders, art from tools without a clean licence) are marked as temporary in their file or folder name and in the provenance table, and a check keeps them out of release builds.

On screen, the pixel grid has to survive the engine too (check in captures, fix with `gd-shaders` when filtering is the cause):
- Sprites and the camera snap to whole screen pixels at the current zoom; one art pixel is at least 2 screen pixels.
- Movement is fast and even: one step under a second, linear, never a slow creep (slow sub-pixel motion makes pixels jump out of rhythm).
- Text and numbers live on a UI layer at screen resolution, placed from the art position, never drawn into the pixel layer; keep them off the units they label.
- Fog, vignettes and darkening layers never cover the places where units and buildings stand.

## 4. Eye rules that cost the most rework
The full set by family (ground, vegetation, buildings and props, units and animation, portraits, effects and lighting, scene and cover art, whole-screen composite) is in [references/eye-rules.md](references/eye-rules.md). The ones that came back most often:
- **Touch the ground.** Shadow height follows each column's real foot line; a dark contact shadow under feet and walls; no uniform ink base line; grass hugs the wall base; no ellipse "rug" under buildings.
- **Same voice.** A new asset matches its approved siblings' shading steps, outline, brightness band and detail level. Too much detail is a common rejection: give "just enough to tell apart".
- **No regular repetition.** Bushes in clusters, not rows; fields as curved plots, not one square per tile.
- **Parts read as what they are.** Check faces and small props at x4-x6: a beard that became a rectangle, a sweat drop that reads as a pimple, a half-face shadow that reads as a scar, a torch that floats instead of sitting in a fist.
- **State changes keep identity.** A hit flash is white inside the outline and keeps the ink outline; a damaged or burning state keeps the parent's size, anchor and foot line.
- **The board obeys its own rules.** A path must not lead to a "hidden" spot; scenery must not imply cover that the rules do not give.
- **Overlays are art too.** UI marks, grids and hatching were the biggest source of screen noise; show them only where needed and keep them out of the lighting pass.

## 5. Workflow C — self-check before showing anything
1. Run `pixel_check.py` on the changed art (and on captures with `--scale` set to the zoom). Fix problems; decide every note. Run the project's own art checkers on the variants too, wherever they sit, and again after every small fix before handing over; if a checker only reads the game's art folder and cannot be pointed at a scratch folder, say so in the report (`pixel_check.py --match-as` still applies the family's rules).
2. For a palette-locked game run `shader_audit.py --images` (from `gd-shaders`) on the source art.
3. Capture the asset **in the engine, in its real scene, at every target resolution**, and in motion when it moves (a short clip or a frame strip at real timing). Stills of moving effects mislead both ways. Confirm a newly placed object really shows: layers hidden by conditions (far or margin layers, a capture mode that hides them) drop it without an error.
4. Look at it alone and in composite, at 1x and at x4-x6, and in greyscale when factions or states must be told apart.
5. Walk the eye checklist of its family in `references/eye-rules.md` (derived states: also its "Derived states" list).
6. Once new art is wired into the game (new files the engine loads, new states or frames), run the project's **full** test suite, not only the art checks: new art switches code paths and can break tests elsewhere.
7. Write down what is still weak. Never call art "good" or "done": say "passes the checker" and ask.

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

**Handing art work to another agent** (a subagent, a parallel session, a headless agent CLI): the brief, permissions and shell hygiene for non-interactive runs, and how to review what comes back: [references/delegating.md](references/delegating.md).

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
- Use only models or APIs whose terms allow commercial use of the output: open weights under Apache 2.0 or SDXL OpenRAIL++, or a paid API with written commercial terms. Use generally available models, not preview versions (their terms and indemnity often differ). Indemnity, where offered, usually covers raw output only; read what it covers.
- Free chat or quota-based tools are for reference only unless the owner has recorded that their output may ship (and their terms allow it); until then nothing they make ships or enters the input chain (style sample, edit base) of an image that ships. An edit starts from the nearest ancestor inside the clean chain.
- Order the image routes by cost: one already paid for (a tool included in a subscription, not billed per image) first; a per-image paid API only when that route is out of quota or its output fails, with a call cap, the cost stated before the run and a back-off on rate limits. Details: [references/routes.md](references/routes.md#licence-chain-and-records).
- Never put other games' art, game titles or living artists' names into prompts or reference inputs.
- Write a declaration sidecar per AI image (model, version, date, prompt, input images, edits after) and keep the per-asset provenance table current.
- Steam asks in its content survey about AI-generated content players will see, including store and marketing art; pixelizing or editing AI output does not remove the duty to declare. Other stores have their own rules: check them.
- Re-read the provider terms when choosing a provider and again before the store page goes up.
Steps of the AI route and its pixel fixer: [references/routes.md](references/routes.md).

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
| Calling two images same or different by eye on a scaled-down sheet | `--diff`: the changed pixel count decides |
| Reusing an asset or look the owner rejected | List the decisions in force (approvals and rejections) before drawing |
| Critiquing shared features (faulting what both versions have) | `--diff` first; judge only the changed region |
| Verdict inverted between versions (shipping the old one, praising its flaw) | Diff, name which version has the flaw at which location, then decide |
| Naming the symptom (speckle, noise), not the cause | `pixel_check.py` first; report grid, alpha, colours before symptoms |
| A blocking flaw filed as a watch item | Reads as another object, broken grid, wrong scale: blocking |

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
