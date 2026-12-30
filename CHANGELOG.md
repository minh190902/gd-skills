# Changelog

Format based on [Keep a Changelog](https://keepachangelog.com/), versioning per [SemVer](https://semver.org/).

## [0.12.1] - 2026-12-30

Keeping a growing set of art in order: names, a library of loose pieces, and renames that do not break the game without a word.

### Added
- `gd-pixel-art` `references/asset-library.md`: one naming pattern held by a test; the file name is the id and is looked up in a catalog; large scenes built from loose pieces that can be reused and can move; bulk renames (missing-art test first, a generated old-to-new table, one rule per commit, byte comparisons, ids in saves kept); retiring old art with a numbered sheet, evidence and hash-checked copies.

### Changed
- `gd-pixel-art` workflow B: a step for filing new art, linking the reference.

## [0.12.0] - 2026-12-29

Decision rights: the skills now say which choices the agent settles alone, which it logs for the owner to confirm, and which it asks about first; and every decision can name what would reopen it.

### Added
- `gd-core` `references/decision-rights.md`: three levels (act, act and log, ask first), the "always ask first" list, how to sort a choice that fits no row, *Provisional* entries, and how to write a "Revisit when" line.
- Templates: `PROJECT.md` gets pillar priority, "Success criteria" and "Decision rights" (this game's exceptions); `DECISIONS.md` gets the *Provisional* status and "Revisit when"; the CLAUDE.md snippet carries the three levels, so they apply even when no skill is loaded.
- `docs_check.py`: notes for provisional decisions waiting for the owner, for revisit dates that have come, and for impossible revisit dates. Notes never fail the check, `--strict` included. New config keys `revisit_labels`, `provisional_statuses`, `closed_statuses`, and `--today` for repeatable runs.

### Changed
- `gd-status` reports provisional and due decisions at session start and lists the agent's own choices at session end.
- `gd-design-review` checks an idea against the success criteria, uses the pillar order on a conflict, and records what would show the decision was wrong.

Existing games keep working unchanged: every new line and section is optional. To get the snippet rules in a game that is already set up, run `tools/install.py` with `--init` again or copy them from `CLAUDE.snippet.md`.

## [0.11.2] - 2026-12-22

`gd-pixel-art`: clearer limits on how much to review, and on what a revision may touch.

### Added
- `references/review-loop.md` "Fresh reviewer before the owner": an agent that did not make the art names the worst three problems, each is checked on a crop, the fix has to win a blind A/B against the old version, two rounds at most.
- `references/review-loop.md` "Revising an approved version": change only the marked regions on the approved version, write to a new folder, prove with `--diff` and `--crop` that nothing else moved.
- SKILL.md points to both from "make" and "self-check".

### Changed
- The project's full test suite runs once, at the hand-off; affected tests are enough while iterating.

## [0.11.1] - 2026-12-21

Repo hygiene: one written release process, and a version badge that can no longer drift.

### Added
- `CLAUDE.md` "Workflow and releases": one worktree per change from `origin/main`, checking other sessions before a release, version rules, fast-forward publish with a `vX.Y.Z` tag, branch and worktree clean-up, and how projects that copy skills keep and upstream their local patches.
- Git tags `v0.1.0` … `v0.11.1` on every release commit.

### Fixed
- README version badge said 0.8.6; `tools/validate.py` now fails when the badge differs from `plugin.json` (with a regression test).

## [0.11.0] - 2026-12-21

`gd-pose-ref` now gets the images onto disk first and looks last. Browsing Pinterest by screenshot and zooming into each pin put every image into the agent's context and forced repeated compaction; the skill is now three phases with an image-read budget.

### Added
- `scripts/collect_pins.js`: browser-side snippet for the COLLECT phase, run through the browser tool's JavaScript call on a Pinterest search page. Scrolls four times, collects after every scroll (the grid drops off-screen pins), returns one compact JSON batch (pin URL, 736x image URL, alt text, query, date) and `"wall": true` on a sign-in wall or captcha. Reads and scrolls only: no clicks, no requests.
- `scripts/fetch_refs.py`: FETCH phase. `--add FILE|-` merges batches into `queue.json` (dedupes pins, a quoted JSON string from the JS tool is accepted); fetch mode downloads at most `--max` (default 30, cap 100) new images a run with urllib, at least 1 s apart (`--delay`, default 2), skips pins and identical bytes already fetched (sha256; duplicates remembered), tries `/originals/` then `/474x/` when a size segment fails, writes `raw/sources.json` (pin page, image URL, query, alt, date, size, bytes, hash) after every file, and prints one summary line. `--dry-run` prints the count, hosts and estimated MB to ask the user. Problems `failed`, `rate-limited` (HTTP 429 or three failures in a row stop the run); note `small`; a folder inside a git work tree exits 2 unless `--allow-git`.
- `contact_sheet.py`: `--per-sheet N` (default 20, sheets `OUT_01.png`...), `--max-side PX` (default 1600, shrinks the cells), `--only LIST` (detail sheets of kept numbers), `--drop-small`, `--near-dup BITS` (8x8 average hash on the fitted image), `--list`. Numbers now follow the file's place in the inputs and never shift when images are left off. JSON gains `cell`, `sheets`, `dropped` and a `sheet` per cell.
- SKILL.md: a third rule on top (get images onto disk first, look last), the workflow rewritten as COLLECT, FETCH, READ with an image budget of about six reads a session (1-2 triage sheets, up to 4 detail sheets), a subagent hand-off for bigger topics, the user's go-ahead per download run, and a fair-use paragraph; new anti-patterns (screenshot browsing, opening raw images one by one, reading 40 images in the main session, one big download).
- Tests: `FetchRefsTest` (file:// and a local HTTP server, no real network: add, dry run, fetch, rerun, duplicates, failures, size fallback, 429 stop, git guard), `CollectPinsTest` (snippet present and read-only; `node --check` when node is installed), two new `ContactSheetTest` cases (paging, `--only`, filters, `--max-side`).

### Changed
- `contact_sheet.py` defaults: cell 240x320 (was 300x400), 20 images a sheet, text output one line per sheet plus the dropped numbers (the per-image list moved behind `--list`); the `too-many` note now starts above 40 placed images.
- `references/finding-references.md`: route 1 collects links with the snippet (at most one screenshot, no opening pins one by one), a new "queue and fetch" section (dry run, user's yes per run, rate limits, outside git), route 2 can feed pasted URLs into the same queue, the folder layout with `queue.json` and `raw/`.
- `references/reading-poses.md`: a "Triage, then detail" section (what each look decides and where it is written, fixed numbers, subagent above about 24 kept images).
- Templates: `pose_notes.json` gains a `triage` block (sheets, keep, mirror, drop with reasons); `sources.json` shows the fields `fetch_refs.py` writes; `pose-card.md` records queries, fetch runs and image reads used.
- README and plugin descriptions describe the three phases.

## [0.10.0] - 2026-12-21

New skill `gd-pose-ref`: find pose references and read them into numbers for a 3D pose or animation config and a checker, before any art is made. Born from a two-hand spear pose that read as "three arms" at game size until real grips were measured.

### Added
- `skills/gd-pose-ref/SKILL.md`: when to use (a new motion or weapon, a 3D pose that looks wrong for no clear reason, user-shared references); two rules on top (references are eye-only and never go into an image or video model, the repo or a trace; a range over many bodies beats one striking photo); an eight-step workflow from topic to config, pose card and eye check; a generic worked example; anti-patterns.
- `references/finding-references.md`: sources (Pinterest first, pose libraries, historical martial arts, sports, figure-drawing plates); route 1 with a signed-in browser tool (read that tool's skill first, pins one by one at human pace, no bulk download, never sign in or type a password for the user) and route 2 with images the user saves; search terms per pose type (polearm grip, thrust, staff, bow, crossbow, sword and shield, run cycles, carrying, hit reactions, idle, mounted); usability rules; the folder layout with `sources.json`.
- `references/reading-poses.md`: body-unit rulers (shoulder width from the head in side views, body height), the measure keys and their units, reading order, from ranges to key poses, variants and checker bands, the spear worked example with ranges, common misreadings.
- `scripts/contact_sheet.py`: numbered contact sheet of a folder or list of images, source URL per number from `sources.json`, `--grid N` height bands, `--mirror` to face one way, `--cols`, `--cell`; stdlib PNG decoder, Pillow used when installed for JPEG/WebP/GIF/BMP and EXIF rotation. Problems `unreadable`, `bad-sources`; notes `no-sources-file`, `no-source`, `small`, `too-many`.
- `scripts/pose_ranges.py`: pose notes to n / min / median / max per numeric measure (with image numbers) and counts per named measure, `--view` filter, `use: false` skipped. Problems `not-a-number`, `out-of-range`, `bad-value`; notes `unknown-measure`, `few-samples`.
- Templates: `sources.json`, `pose_notes.json`, `pose-card.md`.
- Tests: `ContactSheetTest`, `PoseRangesTest`, fixture `tests/fixtures/pose_ref/`.

### Changed
- `gd-core` routing table, README (skills table, tools, counts), install profile `coding` and the plugin descriptions list the new skill.
- `gd-pixel-art` Workflow B step 5: key poses come from numbers read off real references (`gd-pose-ref`).

## [0.9.0] - 2026-12-12

Packaged an owner-approved workflow for animated units into `gd-pixel-art`: the hybrid frame route, where a 3D rig carries a few AI-painted keyframes to every frame by UV lookup, from a ten-round campaign on one infantry unit (18 frames, three factions) with independent re-measurement. No script change.

### Added
- New reference `skills/gd-pixel-art/references/animated-units.md`:
  - Why neither a pure 3D render (crude colour patches) nor an AI repaint per strip (weapon shape and face drift, walk flicker 34 %) nor per-frame code patching holds up; four architectures compared (strip repaint, pure UV lookup, paper doll, hybrid frame) on consistency, quality, AI calls, factions, new motions and runtime.
  - The pipeline: one rig per body type with a pose library; per-frame UV (+ island), depth, material id, part id, normal and socket passes; 3-5 keyframes per motion group repainted by AI in one image with a trace-and-polish prompt (keep silhouette, pose, grid, palette; polish face, hands, clusters; a free redraw changed the pose and added a full black outline); post-processing to grid, palette and the pre-AI alpha; back-projection into the texture and propagation by UV; head and weapon tip as stamps placed by socket and depth; thin shafts drawn 1 px in two tones; temporal flip-kill and 8-neighbour cleanup; decoding to (material, tone) arbitrated by the material pass so faction swap is a LUT.
  - Lighting for units: keep the painted shading (runtime normal lighting dropped match from about 91 % to 79 % and speckled cloth); sun variants by a ±1 tone shift and a night tone ramp with a 1-px warm rim, both marked as trial notes.
  - What failed: per-frame code patching (diminishing returns), a turnaround sheet to fill texture holes, AI-drawn hand stamps and rotated weapon stamps at horizontal angles, UV lookup for hands.
  - Cost model (about one AI call per motion group against one per strip) and a measurement recipe: overlap and motion-compensated flicker, similarity over the silhouette union, 8-neighbour orphans, weapon-tip IoU, head identity, with the lenient definitions that inverted rankings (intersection similarity, 4-neighbour orphans, "same part" flicker).
  - Licence notes on tools researched for the route (UV unwrapping for pixel texels, pixel fixers, palette swap, open-model options and their terms).

### Changed
- `SKILL.md`: a "Hybrid frame" row in the route table, a pointer from the animation step in Workflow B, and one anti-pattern row.
- `references/routes.md`: the hybrid frame route under "Hybrids that worked".
- `references/lighting-variants.md`: the untested idea about units replaced by a pointer to the unit lighting trial note.
- `references/review-loop.md`: lenient metric definitions under "Metrics in a review".

### Not done
- `pixel_check.py` and `compare_sheet.py` unchanged: flicker and similarity measures need per-frame part and material passes the checker does not have.

## [0.8.9] - 2026-12-09

Packaged three owner-approved pixel-art world-map runtime techniques into `gd-shaders` as generic recipes: clump-masked tree wind gusts, mask-driven layered water, and a candlelit paper overview zoom. Moved the three rich recipes into a new reference (`references/living-map.md`) to keep `references/shader-recipes.md` compact. No script change.

### Added
- New reference `skills/gd-shaders/references/living-map.md` (linked from `gd-shaders/SKILL.md` §6 and `references/shader-recipes.md`):
  - **Wind gusts on trees by clumps:** short vertex-sway summary followed by the clump-masked gust recipe (segment real leaf tufts first from stepped bright-crown seeds with dark-penalized Dijkstra, shadow absorption, and merging tufts under ~12 px; then group whole tufts into 3–5 sway groups on the tuft adjacency graph targeting 0 tufts cut and ≥ 95 % of group borders on dark crevices — explicitly warning against Voronoi/lobe-center cuts because they slice tufts; back canopy eroded in all 8 directions so no back pixel shows on bright rims while crevices stay sealed; 1-px transparent margin, immobile trunk/roots locked to `clump_id = 0`, 1 whole art-pixel shift, 0.72 s gust in 160 ms steps with 80 ms band lag and 4.8 s calm / 2.4 s windy rest, per-tree world-x phase, close zooms only and static in winter), Godot 4 `canvas_item` sketch, common mistakes (Voronoi/lobe-center cuts, partial back-canopy erosion, unhidden static duplicate, unpadded border clipping, trunk outline not locked, missing contact shadow/winter variant, duplicate `class_name`), trial notes (blue-channel level `64` core tufts for a two-strength mask; swaying whole forests by tile groups on a close static scene; slow continuous sway rejected as jitter), and checks (tufts cut = 0, ≥ 95 % crevice-border share, separate mask for sparse autumn canopies, multi-zoom/GIF/`shader_audit.py`).
  - **Layered water driven by a baked mask:** short shimmer summary followed by the quantized RGB8 mask contract (`R` 6 depth steps, `G` dark north bank / bright shallow edge / natural-only damp rim, `B` narrow river / wide river or marsh / sea, plus the matching terrain/sand-bar generator `G`-channel contract and optional low-res `flow_map`), base-art water color gate, locked-palette config uniforms, restrained level-A defaults (2.0 Hz shore lap, 3.0 fps 2–3 px streaks, half-speed still ripples, hour-based `night_dim` sparkle cutoff), Godot 4 sketch, common mistakes (including the 2-px river pitfall where 1-px shores on both sides leave 0 px of animated core — keep ≥ 2 px core or one-sided shore; overview exit clobbering the water material via `set_season()`; damp rim leaking onto bridges/snow), trial notes (terrain bathymetry upgrade, level-B / hybrid depth alternatives), and verification checklist.
  - **Paper map under candlelight (overview zoom):** dedicated far-zoom physical-paper architecture keeping close-zoom particles, static smoke icons, and multi-pass bloom off at overview zoom; three-layer stack (`overview_paper` surface shader for season LUT, 1-px river glint, domain-warped brush ink-wash zones, settlement-cleared drifting cloud shadows, and faint weather tint; integer `Node2D` ink overlay for dashed haloed march arrows, label-avoiding seal stamps, ink-dot regional weather, flags, coiled smoke, and 2×2 night lamp dots; single-pass `overview_candle` `SubViewport` with warm off-center candle falloff, darkened desk, and crisp non-bloom city halos), approved hybrid defaults (level B candle/wash/arrows/seals + level A clouds/weather), common mistakes (night rain vanishing in dark ink, duplicate smoke icons, label overlap, close-zoom material reset on exit), trial notes (pure A/B alternatives, LUT-ring quantization for strictly palette-locked lighting), and verification checklist.

### Changed
- `skills/gd-shaders/references/shader-recipes.md`: kept the short simple forms of recipes 7 and 8, added a short recipe 9 stub, and linked each to its full section in `references/living-map.md`.
- `skills/gd-shaders/SKILL.md`: added one line in §6 linking `references/living-map.md`.

### Not done
- `shader_audit.py` unchanged: all three recipes pass existing checks (`filter_nearest`, no `==` on colors, `--images` on baked art and clean runtime captures).

## [0.8.8] - 2026-12-08

Rules from a late round of layered portraits (headwear and armour for new faces, soot and road-dust overlays after a battle, grey strands in hair), 13 friction-log entries: six sorted into rule changes in two references, the rest already covered (layer boundaries, anchoring to the outer surface), specific to one project's tools, or tried on options the owner did not pick. No script change.

### Added
- Routes, layered assets: borrowed overlay colours are filtered by what they read as (never the skin ramp, no blue-leaning colours or saturated reds for soot, a warm earth hue for dust), by hue as well as saturation, in the tool.
- Routes, layered assets, colour budget: shade a part casts on the base is one more step of the base's ramp when the bare base lacks it; a colour a cover gives back returns as soon as any pixel of it shows (a new feature pass with eye whites); recount the assembled image after any base or feature change and lock every ramp reference of the outfit, including those left at the base's defaults.
- Eye rules, portraits: a cheekbone bump in the 3D base casts a small blotch that reads as a rash and slips past size-threshold cleanup; light strands over hair are short 4-connected runs, not 1-px diagonals; dust falls from above (shoulders and cheeks, only a sparse top edge of the hair) and isolated pixels are dropped after scattering; a contrasting helmet liner along the cheek guards reads as painted streaks.

### Not done
- `pixel_check.py` and `compare_sheet.py` unchanged.
- Entries on one project's tool parameters and test assumptions, and on a headwear shape the owner did not pick, were left out.

## [0.8.7] - 2026-12-07

Rules from a terrain, vegetation, prop-grounding and time-of-day lighting campaign plus three portrait headwear rounds (cylinder shading, layer ink boundaries, cloth folds, curved rims and dark-on-dark headwear): sorted into one new reference (`lighting-variants.md`) and updates across all five gd-pixel-art references, `SKILL.md` and the review template; no script change.

### Added
- New reference `references/lighting-variants.md` (linked from `SKILL.md` and `eye-rules.md`): why one fixed baked sun breaks time-of-day readability; directional sun variants plus an unlit night variant drawn at normal material brightness (never pre-darkened, which double-darkens under runtime ambient, and never reusing the noon variant); why normal maps were dropped at small pixel sizes; per-route variant production (AI exact-preservation redraw prompt, code sun parameter, 3D multi-light render); cast shadows from one shared vector source (no tested default offsets), trial notes (not owner-approved) on one silhouette mask across variants and on small outlined props losing shape when the lit-side outline is dropped, contact shadows in every variant and shadow-side-only outlines skipping ground contact; mandatory runtime-ambient simulation row and `compare_sheet.py --cols` + `--append` layout guidance.
- Routes, AI image: new subsection "AI organic assets: key, pack, lock" (flat chroma-key background with tight key-out threshold, tight crop and two-stage grid pack to target game-pixel width or height for tall shapes, cell-majority alpha, perceptual Lab palette lock restricted to the subject's material groups, 4-neighbour alpha drop and 8-neighbour mode cleanup, 1-px shadow-side material outline skipping ground contact, `pixel_check.py --strict`).
- Routes, AI image step 2 and Review loop: no external reference images in AI prompts (enlarged grid-packed style sample marked "for style only"), target sizes stated in game art pixels and relative to a person plus cluster sizes and explicit silhouettes per candidate; scale sheets with real person/building sprites and a person-head-height guide line.
- Routes, code route: new subsection "Hand-drawn character grid" (plain-text pixel grid + palette legend compiled to PNG, protected asset set so procedural scripts never overwrite hand work, guidance masks as hints rather than auto-paint, numbered defect lists with purposeful details clustered big-to-small, weathering kept distinct from burned states).
- Eye rules, buildings and props: new subsection "Grounding props" (shared sun vector/darkness/edge style, no continuous bottom outline with earth-blended base edge, purposeful bare-earth patches instead of round rings, 2-3 step contact shadow — at least 2 steps on speckled grass, drawn as filled ellipses rather than scanlines — with ~1-px turf sink, irregular post-lighting grass overlap, small transition details, and idempotent placement in the generator immediately before saving).
- Eye rules, vegetation: hue-shift foliage ramps (cool blue-green shadows, olive midtones, warm yellow-green highlights) instead of value-only shifts.
- Eye rules, portraits and Routes (3D, layered assets): headwear sized to hair contour to avoid temple intersection artefacts; period headwear needs a top/crown structure (a plain shell reads as a modern beanie); dark headwear on dark hair needs a lighter body step even with a contrasting band while dark headwear on light/silver hair needs no lightening; borrow existing face/outfit colours near the cap; vertical rendered cylinders shade to one flat step (use distinct band colours for tiers); inter-layer boundaries consume 1 px of ink and swallow rings under ~1.5 px (keep rims and folds on the same unoutlined layer with ≥ 0.7 px width, split an upper tier to get a 1-px separation groove); curved lower rim with slight sag and flare on cloth cylinders (a straight horizontal bottom row reads as a tin can/box).
- Routes, bake chain hygiene and Review loop, no-drift check: adding a new parameter to an existing bake tool must leave the default value byte-identical across all existing assets or boards (verified by hash).
- Review loop, in-engine captures and review template: match the exact season and time of day under review (never trust a default preset that may show another season) and stamp capture parameters onto the sheet.
- Delegating, calling an agent CLI from a script: pass absolute paths for flags such as `--settings` and read the log output (a relative settings path in a temp working directory failed while returning exit code 0).

### Changed
- `SKILL.md`: linked `references/lighting-variants.md` in section 2, noted hand-drawn character grids in the route table, tightened the "Touch the ground" bullet in section 4, added season/time-of-day capture stamping in section 5, and added three anti-pattern rows in section 9 (pre-darkening night sprites, outlining ground-contact edges, trusting exit code 0 on headless CLI runs).

### Not done
- `pixel_check.py` and `compare_sheet.py` unchanged: grounding, lighting variants and headwear geometry rely on the project's layer and lighting data.
- `gd-shaders` unchanged: no entry touched shaders.

## [0.8.6] - 2026-12-07

Fixes from a twelfth round of layered portraits (headwear on dark and wide hair, worn items on the chest, expressions on faces with a moustache) and an agent CLI run whose models and image quota changed: 15 friction-log entries (four on soft caps merged into one rule, one already covered and only clarified), sorted into rule changes in three references, no tool change, none dropped.

### Added
- Eye rules, portraits: a dark cap or band on hair of the same darkness gets a light rim line or a step of colour apart from the hair (a dark cap on black hair was hardly seen); a soft cloth cap bulges 1-2 px at the middle of its sides (straight sides read as a metal helmet, a bulge set high swallowed the knot and ties), and a wide hair dome pushes the cap's shoulder step up, so flatten the hair under the item to lower it.
- Eye rules, portraits: role comes from the outfit or the pose, not from an item pinned on the chest (an item with no reason in the scene read as pasted on); an item that stays needs a radius of 4 px or more at 64 px, beads strung together read as one band, and an item in the collar's tone is lost.
- Eye rules, portraits: a sweat drop is placed per expression; with raised brows a drop at the brow's end read as a white patch like a bandage, so it moves down to the outer cheek, shown to the owner since it can read as a tear.
- Routes, layered assets: detail lines (folds, ties, stitches) follow the outermost surface of all the item's parts, not the first part's; a borrowed ramp of three steps leaves no light step for a highlight, so borrow a four-step ramp or drop the highlight.
- Delegating, calling an agent CLI from a script: take the model name from the tool's own list and a setting, never hard-coded in the runner (names that worked a week earlier came back as unknown); a text check passing does not prove image quota, so make one small real image before splitting a batch (the second image hit a 429 with a reset a week away). A runner that keeps the out-of-quota mark only in memory loses it in each new process; run a batch in one process or write the mark to a file.

### Changed
- Eye rules, portraits: the rule for a mouth under a moustache or thick beard names the eye shape beside the brows (narrowed, curved eyes for a smile; raised brows for fear). The entry was a repeat of one already in 0.8.5, so no new rule was added.

### Not done
- `pixel_check.py` unchanged: cap shape, chest item size and drop placement need the project's layer data.
- gd-shaders unchanged: no entry touched shaders.

## [0.8.5] - 2026-12-05

Fixes from a check of every image in a game's art folder, a first round of real scene art, and a tenth and eleventh round of layered portraits (facial hair, closed eyes, headwear, armour, straps and other worn items): 36 friction-log entries (duplicates merged into one rule each), sorted into rule changes in all five references, no tool change, none dropped.

### Added
- Routes, AI image: a new subsection "AI scene art: clean up after forcing". Why: a painted AI scene forced onto a low grid and then the palette broke up (orphans at 9-16 per thousand, warped blocks, lost texture), and smoothing first blurred thin lines. The order that helped: remove small clusters, open and close per colour region (down to 1-4 per thousand), redraw edges along the layout mask, replace noisy areas with a code texture that has a rhythm, thin details by code; and a reminder that fewer orphans is not the goal.
- Eye rules, scene and cover art: small figures read as people (head, shoulders, arms, legs, a foot shadow, a pose with a reason) or are left out below a height found on a sheet; figures 6-15 px drawn by code or shrunk from a big sprite read as lumps, seated ones as boxes. A staging pass asks what stands where it has no reason (a lamp alone in a yard, an object cut by the frame edge, a white blade read as a letter).
- Routes, code route: one line naming pixelfx (MIT) as a licence-clean source of code-drawn animated effects such as fire and candle flames; it does not turn images into pixel art.
- Eye rules, every family: overlapping rows of plates, scales or shingles show each row's edge in front of the row below (hidden edges read as smooth cloth; dotted gaps as fur; gap lines in an ink colour, not the covered layer's).
- Eye rules, portraits: sizes for long beards (radius about 4.4 px or more with a 2-px outline), chin tufts (dropped or 4 px or more, tapered) and cheek hair (reads only where it sticks out past the face edge, tapered, 4 px at most), with a character map of the free skin before placing strands; a closed eye is a sagging lid with socket shade, not a straight ink row; eye whites found against the surrounding skin (cream AI whites were taken for skin) and narrowed on wide-open eyes; expressions in the brows when facial hair covers the mouth; a sweat drop placed from the brow, soot as grey 2x2 clumps with a charcoal core; headwear against the hair volume and the frame (cap over the hair, cone on top for a pointed hat, rows between brow and brim, the frame's top row, ties on their own layer, a dark band on dark hair).
- Routes, AI image steps 3 and 4: redo one feature of a shipped face from the shipped image enlarged x8, replacing only the eye and mouth boxes; one option per asset is too few.
- Routes, layered assets: count the colour budget before rendering, give every colour reference a step count, give items worn by many bases a one-step version or a borrowed colour; shared parts know the base's features (a strap for bearded bases, a strap that stands clear of the surface); test the variant with no parts; a person's own marks are a code layer, never taken from the AI image; a cap's front edge covers the hair under the brim.
- Routes, bake chain hygiene: ship and declare steps take the group to work on (run over everything, they broke old groups when a new unfinished entry appeared); a job file rewritten whole still renders a subset by name; a registry edited by hand is loaded back and checked for trailing commas and duplicate names.
- Review loop, comparison sheets: options differ where the owner will see them (not in hair the headwear will cover); keep the "before" image; borrowed columns and missing counterparts are labelled; a project's own sheet script builds only the sheet asked for and checks its font's glyphs. Delegated work: in a shared worktree, review your own files one by one and leave another agent's half-edited file to them.
- Delegating: tool paths in a brief come from the project's own constants and are checked; JSON written through a heredoc breaks silently; line-ending rules change with `.gitattributes` after a merge; wait for long renders with a loop on the last expected file where `sleep` is blocked.
- Tools reference: with `--strict`, notes alone give exit 1, so read the summary line with the exit code; set `orphan_permille` from the highest value in the approved batch and give each image size its own rule. Why: one batch of 64x64 faces ran 5-7 per thousand against a ceiling of 5.

### Not done
- `pixel_check.py` unchanged. The orphan ceiling for small portraits is already a per-rule setting (`orphan_permille`), so the fix is how a project picks it (now in the tools reference), not a size-based formula in the tool: a formula would guess at what each family's approved art measures.
- No generic check for headwear touching the frame's top row, beard sizes or white-ring width: they need the project's layer data. A mouth measured small under a moustache and passed was reported again; the 0.8.4 "not measured" rule already covers it, so nothing was added.
- gd-shaders unchanged: no entry touched shaders.

## [0.8.4] - 2026-12-05

Fixes from an eighth and ninth round of real use of gd-pixel-art (layered portraits with hair parts, facial hair, old and young faces, several face sizes): 25 friction-log entries (four pairs of the same family merged), sorted into rule changes in four references, 3 tool changes (two in `pixel_check.py`, one in `compare_sheet.py`) with tests, none dropped; plus a fix found in use: `exclude` now applies to files named on the command line.

### Added
- `pixel_check.py`: a `--match-as` path that matches no rule (a typo in the family folder, or a config with no rules) stops with exit 2 and lists the rule patterns. Why: a scratch variant checked with a wrong family path ran on the defaults and reported 0 problems, read as "the family cap passed".
- `pixel_check.py`: a new problem `not-measured` when no opaque pixel is left to check (an empty export, or ignore boxes over the whole image): every other check passed on nothing.
- `pixel_check.py`: `exclude` patterns apply to files named on the command line too, not only to folders it searches; skipped images are counted (`"excluded"` in `--json`, a line in text) and a run where every image is excluded stops with exit 2. Why: a check of a game's art as an explicit file list (`git ls-files`) checked colour look-up tables as sprites and reported 5 false blocking problems. Applying the patterns (rather than only printing a line) keeps a file list and a folder walk giving the same result.
- `compare_sheet.py`: the `near-identical` message gives the changed pixels, their box (`"bbox"` in `--json`) and the share of the box that changed, and its fix names the `--crop` to that box; `--diff` reports `box_pct` (changed share inside the changed box) beside the share of the whole image. Why: options differing in one feature (about 300 px of line work) fell under 1 % of the image and failed as near twins.
- Eye rules, every family: the outline closes background gaps narrower than about two outline widths plus one (a lock beside the jaw read as a sideburn beard); the 3-px rule covers moustaches.
- Eye rules, portraits: hair parts against the head's silhouette (a bun clear of the crown and off centre, no lock past the hair's edge, hair over a shoulder at the coat's depth, a knot behind the shoulders high enough to show); a minimum size table for facial hair (square moustache bar, "T" strands, a round chin tuft read as an open mouth); a one-sided smirk keeps two rows; no side light on the neck and thin limbs (a bruise at x1); line colours from the person's own ramp (grey brows survive a line-forcing pass) with a test against the defect coming back; age marks per person and said in the AI instruction.
- Routes, AI image step 4: each option gets its own instruction (two runs of one prompt differed by a few dozen pixels); neutral assets leave little room.
- Routes, layered assets: a size table per tier of the base; per-variant overrides (a hair colour step, a subtracting block); covers stay outside what they cover (skin dots through a hair knot's gaps).
- Routes, bake chain hygiene: one source per fix across tools (a fix missing in the assembly tool stopped the ship step); a defect that came back gets a regression test; rerun from the step that changed; a reused render gets its own job file and a missing job is named.
- Review loop: art not wired into any screen is shown in a test scene that loads it like the game, and the sheet says so; a measurement that could not be made is "not measured", never a pass (a mouth covered by a moustache measured small and passed); small-feature options are measured with `--crop`.
- Delegating, shell and file hygiene: silent line-ending traps (a `grep` for `\r` in Git Bash finding nothing in a CRLF file, a heredoc turning `\r\n` in code into a line break, `sed -i` turning CRLF into LF); cast 8-bit colours before adding; long renders run in the background or in batches.
- Tests: `--match-as` with no matching rule, and with a config without rules, exits 2; `exclude` skips a matching file whether it is found in a folder or named on the command line; an empty image and an image fully under ignore boxes fail with `not-measured`, a partly ignored one still passes; the near-twin message carries the box and the crop to use, and `box_pct` is reported.

### Changed
- SKILL.md: the checker lines name `not-measured`, the `--match-as` stop and `--crop` for small-feature options; the metric example in the top rules points to the review loop and two overlapping anti-pattern rows were merged (204 lines, 26,512 bytes against 26,532 before).

### Not done
- No generic check for skin showing above the hairline, mouth size under a moustache or facial-hair minimum sizes: they need the project's id pass or feature data. The rules ask the project's own checkers to report them, and to say "not measured" when a feature is covered.
- gd-shaders unchanged: no entry touched shaders.

## [0.8.3] - 2026-12-04

Fixes from a seventh round of real use of gd-pixel-art (wounds and loose hair on layered portraits, an agent CLI working while quota ran low): 10 friction-log entries, sorted into 10 rule changes and 1 new test, no tool change, none dropped.

### Added
- Routes, layered assets: marks that only recolour a surface (scar, scratch, bruise, soot, tattoo) are a 2D layer drawn after the outline pass and placed from the face's landmarks; the cut-from-the-surface shell is now only for things with thickness (bandage, gauze, patch). Blocks of one ring or cluster overlap by at least 1 px (a 1-px gap becomes a lone ink dot). Passes after assembly see the parts: a size-based cleanup runs before the parts cut the area or takes their mask; a jagged-edge pass leaves out features on that edge (a bun turned into a flame tip). Temporary overlays (wound, dirt, blush) have a fallback with no new colour, picked by the tool when the cap would be exceeded.
- Eye rules, portraits: wounds from the skin's own steps plus at most one core colour, with a mottled edge and an offset lobe; solid red lines read as a symbol and a one-colour bruise as a sticker; a dark wine-red core reads as a bruise, a dark purple one as a hole.
- Eye rules, every family: the 3-px band rule also covers an upper layer whose every pixel next to the layer below gets inked (a lock of hair over skin needs 3 px or more).
- Routes, bake chain hygiene: every reader of a registry or job file stops on an unknown key (other than `_` notes) with the file, the key's path and the known keys; a key written one level too high was silently ignored.
- Delegating: a bake script merges its own entries into a shared registry, never rewrites the whole file (a rewrite deleted another task's entries); inline code with nested quotes is the usual blocked command, so the brief asks for script files run one at a time; detect quota by the tool's exact error status, not by searching the output for "quota" or "429"; expect a short and a weekly limit; resume cut-off work with a continuation brief (done, left, state files, no re-reading).
- Tests: `pixel_check.py` stops (exit 2) on a key placed in a rule that only the top level takes (`exclude`, `rules`) or nested under a made-up object, naming its path; a valid config with `_` notes still passes.

### Changed
- Routes, layered assets: scar, soot and tattoo moved from the shell rule to the new 2D-layer rule.

### Not done
- `pixel_check.py` unchanged: it already stops on unknown keys in `pixel_art` and its rules (since 0.7.0), which is stricter than the warning asked for; the new test pins that. A project's own registries and job files need their own key check; the rule says so.
- No check for wound colours or lock widths: they need the project's layer data. gd-shaders unchanged: no entry touched shaders.

## [0.8.2] - 2026-12-04

Fixes from a fifth and sixth round of real use of gd-pixel-art (layered portraits with worn items and outer clothing, five agents working in parallel branches): 12 friction-log entries, sorted into 12 rule changes and 1 tool change, none dropped.

### Added
- `pixel_check.py`: `background_colors` (in `pixel_art` and its rules) and `--background-color RRGGBB` (repeatable): the colours the art is shown on. A new note `background-inside` counts opaque pixels of such a colour that the background around the figure does not reach (transparent pixels and background-coloured pixels joined to the image border count as background), with the first location and the box in image pixels; `"background_inside"` and `"background_inside_box"` in `--json`. Why: a shade step that reused the background colour to save a palette slot read as a hole.
- `pixel_check.py`: keys starting with `_` in `pixel_art` and in each rule are notes for people (why a cap was set) and are skipped; before, they stopped the run as unknown keys.
- Eye rules, every family: no shade step equal to the background; a band under 3 px is all edge (an edge-softening pass recolours it); stains and splashes as a few offset blots, not an even noise pattern (it lines up into a cross).
- Eye rules, portraits: a long thin line parallel to the outline within 2 px reads as a second outline; portrait colours stay off the board's faction colours (step down, check both screens side by side); soft items around the neck wider than the neck, with an uneven edge and a liner under them; rank and status read from layers and repeated details, not from one larger colour area.
- Eye rules, every family: one or two inked specks of another colour inside a part are usually a lower layer showing through a gap.
- Routes, layered assets: things that lie flat on a surface (bandage, scar, soot, tattoo) are cut from a shell of that surface, with the skin's darkest step at the edge instead of ink; know the id pass's code limit and widen it before the last code is taken; cover a lower layer that shows through a gap between stacked blocks with a block of the upper part's own code (an island of one or two pixels of another part, found from the id pass).
- Routes, bake chain hygiene: notes in registry files go under `_` keys that every reader skips.
- Delegating: name the shared registry files other agents edit in parallel (new keys at the end, no reordering, or one file per family); the report lists only the task's files; the person merging stages only the task's folders.

### Changed
- SKILL.md: the checker line names the new `background-inside` note (no other change; the description is unchanged).

### Not done
- `background-inside` matches exact colours only and knows no background by itself: a family without `background_colors` gets no note. A shade close to (not equal to) the background is left to the eye.
- No generic check for small islands of another part: without the project's id pass, `pixel_check.py` cannot tell a specked lower layer from an eye highlight or a spark (1-px specks already count toward the `orphans` note). The rule asks the project's checker to find them from its id pass.
- gd-shaders unchanged: no entry touched shaders.

## [0.8.1] - 2026-12-04

Fixes from a fourth round of real use of gd-pixel-art (agents in worktrees, expression variants of layered portraits, a script driving an agent CLI for image edits): 7 friction-log entries, sorted into 7 rule changes, no tool change, none dropped. Numbered 0.8.1 rather than 0.7.5 because 0.8.0 is already released and a lower number would read as a downgrade.

### Added
- Delegating, the brief: cut the agent's worktree from the latest main and write the base commit and the expected sizes (board, canvas, frames) in the brief; the agent checks them and stops on a mismatch. Every path absolute inside the worktree, the main checkout forbidden by path.
- Delegating, a new section "Calling an agent CLI from a script": one image per call with its paths in the prompt, the image folder added to the tool's workspace, one task at a time, a follow-up call when no output path comes back; success is the expected new file, not exit code 0, and a runner with model fallback says by name which models are out of quota.
- Routes, AI image step 11: code passes after the AI step take the variant (expression, state) as a parameter, overlays go on after them, and each variant is diffed before and after the pass.
- Eye rules, portraits: a smile at 64 px is the two end pixels one row above the middle and mouth trimming must keep them; fear at small size sits in brows, mouth and a sweat drop, not enlarged eyes, with a sideways-glance variant on the sheet.

### Changed
- SKILL.md: the pointer to `delegating.md` names the new brief items and scripted calls (no other change; the description is unchanged).

### Not done
- No script change: the expression and mouth rules are checked by eye and by `compare_sheet.py --diff`, which already exists; the runner checks belong to the project's own runner script.
- gd-shaders unchanged: no entry touched shaders.

## [0.8.0] - 2026-12-04

Token diet: less text in the agent's context at every session start and on every skill load, with the same review quality (the critique rules in gd-design-review, gd-originality and gd-unstuck are unchanged).

### Added
- Manual skills: `disable-model-invocation: true` on the five milestone skills (`/gd-feature-audit`, `/gd-playtest`, `/gd-game-analysis`, `/gd-production-plan`, `/gd-go-to-market`). Claude Code and Antigravity keep their descriptions out of the context; the user types the command. Each also has `agents/openai.yaml` with `policy: allow_implicit_invocation: false` for Codex (`$gd-x`). Every skill writes them as `/gd-x`. When the user's request clearly asks for that work, the agent opens the skill's SKILL.md and follows it; when the skill is only a possible next step, it names the command. gd-pipeline sends store-page, wishlist, price and estimate questions to `/gd-go-to-market` and `/gd-production-plan`.
- `install.py --profile full|coding|design|launch` (default `full`): installs one group of skills, removes `gd-*` folders outside it, filters the rules block to the installed skills, and records the profile in `.gd-skills-version`. `--dry-run` lists removals too.
- `install.py --init` creates `<repo>/.claude/settings.json` when missing, denying reads of engine caches and build output (`.godot/`, `*.import`, `*.uid`, `Library/`, `Temp/`, `Builds/`); images and audio stay readable. An existing file is never changed; the installer prints the rules to add.
- `system_map.py` annotations: `# @gd-writes: …` / `# @gd-reads: …` (GDScript) and `// @gd-writes: …` / `// @gd-reads: …` (TypeScript / JavaScript) mark state changed through signals, event buses or shared resources. A name that is not a state variable becomes a note with path and line.
- Reading rules in gd-core (and the skills that read the design docs): script first (`docs_check.py`, `system_map.py --impact`, `moves_log.py list --kind`, `dialogue_audit.py --stage`), index first (the DECISIONS index, then only the matching entries; SYSTEMS Purpose and Danger zones; the current ROADMAP stage), never a whole map file (.tmj, .tmx, .ldtk).
- `validate.py`: optional key `disable-model-invocation` (true or false); a manual skill and its Codex policy must come together; gd-core routing and the README must write manual skills as `` `/gd-x` `` and only them; a description must not contain `: ` or ` #` (unquoted YAML). `agents/` is an allowed skill entry and `agents/openai.yaml` is not an orphan. `@gd-writes` is not read as a skill name. A manual skill written without the slash in any skill file is an error.

### Changed
- Every skill description rewritten: trigger first, then scope, then the sibling to use instead. Total 11,831 → 8,481 characters; loaded at session start 11,831 → 6,798 (manual skills excluded), 4,555 with `--profile coding`.
- The rules block (`CLAUDE.snippet.md`) 1,941 → 1,533 characters; each line names its skill.
- Detail moved out of SKILL.md into references loaded on demand: gd-core setup steps (`references/setup.md`), gd-pixel-art tool options (`references/tools.md`) and licence records (into `references/routes.md`), gd-shaders finding codes and config (`references/audit.md`), gd-originality log settings (`references/log-config.md`), gd-design-review map configuration and annotations (`references/system-map.md`).
- gd-core routing: "blurry" split between gd-shaders (texture filtering) and gd-pixel-art (source art).
- README: skills in four groups with auto or manual marks, profiles, the settings deny list, annotations, manual skills per agent.

### Measured
Trigger eval with `claude -p` (Opus) on 30 prompts in Vietnamese and English, skills installed by `install.py --init` into a scratch repo, old (0.7.3) and new descriptions:
- 25 prompts for auto skills and for no skill: 23/25 on both versions, the same two misses (a state-impact question in a repo with no code; "is a slime as first enemy OK" went to gd-design-review instead of gd-originality).
- 5 prompts for the manual skills, 14 runs on the final text: 14/14 opened the right skill (the old version loaded it directly, 5/5). A first draft that only told the user to type the command read the skill anyway and did no work; the rule was changed to "open it and follow it".
- Cost per run was unchanged (about $0.30): the descriptions are a small share of a session's context. The gain is room under the skill-list budget (Claude Code about 1% of the context window, Codex 2% or 8,000 characters; 0.7.3 was over it at 11,831 characters) and fewer loose matches.

## [0.7.4] - 2026-12-04

Fixes from a third round of real use of gd-pixel-art (ground and margin props, a layered portrait pipeline, agents run without a person at the keyboard): 44 friction-log entries merged into 31, sorted into 26 rule changes, 2 tool changes and 4 dropped.

### Added
- Layered and 3D portrait rules from a later round: surface details stay on their layer, write the cover order of hand-drawn lines and parts, count blocks per part before rendering, keep a minimal block kit, tilt wide-topped objects; eye rule: meaning must read at game size.
- `compare_sheet.py --row-caption LABEL=TEXT` (repeatable, with `--cols` or `--strip`): a caption in any language under a row label, wrapped to the label column, which widens up to about 200 px; same TrueType font rules as `--caption`. `--json` rows carry `"caption"`.
- `pixel_check.py`: when the config has rules, images that matched none are counted (`"unmatched"` in `--json`, a `hint:` line in text; the exit code does not change).
- New reference `delegating.md`: the brief for another agent (decisions in force including rejections, where it may write, files that place assets, report first, friction log), non-interactive runs (one blocked command can end the run, no background tasks, scripts bypass file-write permissions, permission files built by code, exact command forms), shell hygiene (keep line endings, count characters not bytes), and reviewing what comes back.
- New template `friction-log.md` (date, who, workflow step, what went wrong, how it was got past, proposed change).
- Routes: a "Layered assets" section (split at the 3D block level, anchor each part to the layer under it, an enclosing part removes what it covers, outline and check the composite, done = approved assets rebuilt pixel for pixel); describe period or niche objects to an AI model by shape, not by name; stray dots in a flat render area are hidden geometry poking through; bake chains take `--out` and checkers take paths; placement functions name their coordinate frame.
- Review loop: a "No-drift check" for a changed bake chain (where approved art differs from raw, compare inputs, rerun an old job to 0 changed pixels, a real scene is a baseline only when a rebake reproduces it); "same or different" decided by the diff numbers, never by eye on a scaled-down sheet; the capture must show the layer under review; non-engine images labelled as such; size checks next to a person; measure a metric at the stage it describes.
- Eye rules: colours from the right project colour group; placement physically plausible; thin diagonals one shade step; the self-lit layer outside its parent's darkening material; small effects with identical frames are enlarged or get fewer frames.
- SKILL.md: list decisions in force (approvals and rejections, parallel rounds) before drawing; trace a criticised pixel back from the shipped file; confirm a new object really shows in the capture; every shipped family has its own `pixel_art` rule; two new anti-patterns.

### Changed
- `pixel_check.py --match-as` with no config found above the target now stops with exit 2 and asks for `--config` (before, it silently used the defaults).

### Not done
- Dropped: an import cycle when a script runs as `__main__` (general Python); GIF timing (already in 0.7.3); a composite or freeze-frame tool (decided in 0.7.3: the project owns anchors and capture modes); circled digits missing from a font (`compare_sheet.py` already refuses missing glyphs).
- The reported "pixel_check does not find the config in a nested worktree" could not be reproduced (the worktree has its config); the script now says when no config or no rule applied instead of guessing why.

## [0.7.3] - 2026-12-03

Fixes from a second round of real use of gd-pixel-art (effect strips, AI portraits, ground variants, several agents in one project): 25 stumbles sorted into tool features, rule text, or dropped.

### Added
- `compare_sheet.py --caption LABEL=TEXT` (repeatable): a caption in any language under a column (or a `--ref`), wrapped to the column, which widens up to about 260 px. Drawn with a TrueType font read by the standard library (cmap formats 4 and 12, simple and composite glyphs, so stacked Vietnamese accents work; line height fitted to the real outlines): `--font FILE` (.ttf or .ttc), else a common system font. A character the font lacks is an error, never a blank box. CFF (.otf) fonts are refused with a hint.
- `compare_sheet.py --crop X0,Y0,X1,Y1`: every compared image is cut to the box first, so `--diff` shares, near-twin checks and `--keep-rows` measure a small object in a large capture instead of the whole frame. Not with `--strip`.
- `compare_sheet.py --json` gives the sheet layout: each column's x range, each row's y range (and zoom), each appended row's y range, in sheet pixels.
- `pixel_check.py --ignore-box X0,Y0,X1,Y1` (repeatable) and `ignore_boxes` in `pixel_art` and its rules: boxes of image pixels skipped by every check (no grid edges, no colours, no orphans, cells touching them not counted): UI text and HUD in captures.
- `pixel_check.py --match-as PATH`: match the config rules as if the images sat at PATH (a folder when it ends in `/`), so scratch variants get their family's caps. Every image's report names the rule that matched (`"rule"` in JSON, `rule <pattern>` or `rule none (defaults)` in text when the config has rules).
- gd-pixel-art rules: find every file that draws a criticised pixel before fixing it (an effect can sit in its own strip and be baked into a composite); rerun the project's checkers after every small fix to a variant; the zoom can differ per scene or board size at one resolution and every sheet says which; count free colour slots in a scene or palette budget before drawing a variant; a replacement covers the whole area of what it replaces; one scratch subfolder per agent, engine import or bake scans in the agent's own worktree; baselines come from the real target branch.
- Bake hygiene (routes reference): pin approved outputs (path and hash) so a rerun of the chain cannot replace them; a candidate mode that runs one candidate through the full chain into a scratch folder, with review scripts never writing over raw art; layer order and masks for global passes (brighten, tint) so they do not lift what was just drawn.
- AI route: order image routes by cost (a route already paid for, such as a tool included in a subscription, first; a per-image paid API only when that is out of quota or fails), state the cost and cap calls before a paid run (failed calls count), back off about 30 s on HTTP 429; edit from the nearest ancestor inside the clean chain.
- Eye rules: a cheekbone highlight reads as a scar; AI eyes at 64 px speckle and are rebuilt from a template at the iris by an idempotent bake step; brows lost by sharpening or palette passes; cloth never on the skin ramp; a shared hair block hides a flat hairline, bare heads need their own hair shape; GIF delays are whole hundredths of a second; a rebake compares approved files with the hash of the approving commit.
- Review loop: a capture diff needs frozen effects (a project capture mode), else diff the source art; skip UI with `--ignore-box` rather than loosening `max_bad_cells`; captions on the sheet; crop before diffing a small object.

### Changed
- Quota or subscription image tools stay reference-only unless the owner has recorded that their output may ship (with the terms read); every file is still declared.
- SKILL.md, README and the gd-core tools table list the new options.

### Not done
- A composite tool (an effect strip placed on its base asset by anchor data, written as a GIF) stays out: the project's own bake or preview script owns the anchor data the engine reads. Only the GIF timing note was added.
- No freeze-frame capture: that needs the engine; the skill states the requirement.
- `--caption` draws captions under columns only; row labels and `--append` labels keep the bitmap font. Fonts that need shaping (Arabic, Indic scripts) are not supported; kerning and hinting are ignored.
- Dropped as not specific to pixel art: a heredoc holding `'''` breaks inline Python (write the script to a file); Windows consoles need `python -X utf8` or `PYTHONIOENCODING=utf-8` for accented output (the skill's scripts already print UTF-8 themselves).

## [0.7.2] - 2026-12-03

Fixes from the first real use of gd-pixel-art (burn stages derived from an approved house set, effect strips with an anchor file).

### Added
- `compare_sheet.py --cols N`: an assets x states grid (one asset per row, approved state first, images given row by row) at one zoom, with `--row-labels`; near twins are checked within each row.
- `compare_sheet.py --strip W`: a motion contact sheet, each strip cut into frames W art pixels wide, one row per strip, frames numbered; held frames are not flagged as near twins. A GIF writer was left out: timing is judged on an engine clip.
- `compare_sheet.py --keep-rows N`: derived states must keep the baseline's size, foot line (its lowest opaque row) and the N-1 rows above it, or a `bottom-rows-changed` problem. `--diff` and `--keep-rows` compare against the first cell of each row in grid and strip layouts.
- `pixel_check.py` takes several files or folders in one run (one merged report; an image named twice is checked once; the config is looked up from the first target).
- `pixel_check.py` colour-cap scope per frame: `frame_width` or `frames` in `pixel_art` and its rules, or `--frame-width N`; a `frame-size` problem when a strip is not a whole number of frames; a cap with no tile or frame key still covers the whole image.
- gd-pixel-art workflow: confirm an asset or state is reachable in game before drawing it; a short derived-asset path that inherits the approved parent's locks and lists only what changes; run the project's full test suite once new art is wired in; where review sheets live (a git-ignored scratch folder per round, only cited sheets kept in an approved-sheets folder).
- `compare_sheet.py --ref IMG[:LABEL]` (repeatable): a reference column, such as an approved sibling, shown beside the options but never diffed, row-checked, near-twin-checked or counted as an option.
- `compare_sheet.py --append IMG[:LABEL]` (repeatable): a row under the sheet holding an image at x1, such as an engine capture crop, so one sheet carries options, diff and captures for one question.
- Eye rule and anti-pattern: baked glow on a self-lit layer that washes out a light-coloured parent; test the runtime light at a few strengths (1.0, 0.6, 0.4) before tuning it, and fix the art if the look barely changes.
- Workflow: run the project's own art checkers on scratch-folder variants too, and say so when they cannot be pointed there; when requested wiring cannot be done, show the measured effect without it and name the exact change instead of half-applying it; SKILL.md and the review loop say plainly that the project, not the skill, supplies any composite of an effect on its base asset (from its engine anchor data).
- Eye rules: a "Derived states" checklist (reachable, same canvas, anchor and foot line, diff only where meant, same recipe, effects on their own anchored layer) and the colour-cap scope for effect strips; review-loop notes on label limits, state grids, strip sheets and judging an effect on its base asset in the engine.

### Changed
- `compare_sheet.py` `too-many-options` no longer counts the `--diff`/`--keep-rows` baseline (current + 4 options is fine).
- `compare_sheet.py` label errors say the limit (1-4 of A-Z, 0-9, `-`) and that captions go in the message to the owner. The docs say the `--diff` share and box are printed in text mode too.

## [0.7.1] - 2026-12-03

Review fixes for gd-pixel-art after a blind A/B test: with the skill, reviewers caught more flaws but passed fewer approved images, and reviewers in both arms invented defects, judged version pairs backwards and named symptoms instead of causes.

### Added
- `compare_sheet.py --diff`: the first image is the baseline; an extra row marks every changed pixel in magenta on a darkened copy, and each option gets its changed-pixel count, share and bounding box (text and `--json`). Options of another size get a `diff-size-mismatch` note.
- gd-pixel-art "Reviewing images" procedure (SKILL.md Workflow C, detail in the review-loop reference): baseline first, diff version pairs and review only what changed, run `pixel_check.py` and report causes before symptoms, give a location for every defect and verify it on an x4-x6 crop, blocking vs watch (anything that reads as another object is blocking), "no blocking issue" as an expected answer; a symptom-to-cause table and a findings format.
- Anti-patterns: hallucinated defect, critiquing shared features, verdict inverted between versions, naming the symptom not the cause, a blocking flaw filed as a watch item.

### Changed
- Workflow D, the review request template and the report format show the diff against the current version and list findings with locations.

## [0.7.0] - 2026-12-03

Pixel art made by an AI agent and approved by a human owner: the lessons of a long art campaign turned into one workflow, two tools and checklists.

### Added
- `gd-pixel-art`: route per asset family (code, 3D render, AI image, hybrids) chosen by a one-asset experiment on a sheet; what to lock before drawing (scale ruler and camera, grid and zoom per target resolution, palette and shade steps, per-family colour caps, outline rule, ground contact, reference asset); making, self-check, owner review and after-approval workflows (freeze, record, byte-identical rebake); the eye rules that cost the most rework; the licence chain and store disclosure for AI images; a table of the agent's own anti-patterns (self-approval, one resolution, motion judged from stills, a forgotten pipeline step, bending approved art to a metric, internal codes in questions, near-identical options, no stop rule).
- `pixel_check.py` (gd-pixel-art): finds the size of one art pixel (1:1, whole-number zooms, captures) and reports `non-uniform-grid` (non-integer resizes, AI images never put through a pixel fixer, blur or sub-pixel movement in captures, a grid that does not match `--scale`), `partial-alpha`, `too-many-colors` (per image or per tile, caps per path pattern in `gd.config.json` `pixel_art.rules`) and an `orphans` note per thousand pixels. Stdlib PNG decoding; tuned on about 700 shipped pixel-art images with no grid false alarms.
- `compare_sheet.py` (gd-pixel-art): options side by side at whole-number nearest-neighbour zooms with a big letter under each column (built-in bitmap font, stdlib PNG writer); fails on options that differ in under 1 % of their pixels, notes more than 4 options.
- References: eye rules by family (ground, vegetation, buildings and props, units and animation, portraits, effects and lighting, scene and cover art, whole-screen composite), routes (code, 3D to pixel, AI to pixel with the pixel fixer and zone palette lock, hybrids, licence chain, bake hygiene), the review loop (sheets, captures at every target resolution, plain-language questions, metrics as guards, the stop rule). Templates: art review request, asset provenance table and AI declaration sidecar.

### Changed
- gd-core routes pixel-art making and review to `gd-pixel-art` and lists its two tools.

## [0.6.0] - 2026-11-26

Practical fixes from an evaluation of the skill set (router test, blind A/B against no skill, scripts run on a real game): tools that work with zero config, fewer false alarms, more engines, and steps that send the agent into the code instead of stopping at a tool's output.

### Added
- `shader_audit.py`: Unity projects (texture import `.meta`: `unity-filter` for Bilinear/Trilinear in a pixel game or on a lookup texture, `mipmaps`, `compression` on palette-locked textures) and web games (`linear-filter` for WebGL `LINEAR`, `canvas-smoothing` when neither `imageSmoothingEnabled = false` nor `image-rendering: pixelated` is set). `Library`, `Temp`, `dist`, `build` excluded by default.
- Shader recipes: 3D counterparts (post-process palette lock, toon bands in the light function, per-instance state uniforms, inverted-hull outline, alpha-clip dissolve, pixel-art 3D).
- gd-shaders Workflow B: trace every uniform and modulate setter in game code (two features driving one uniform), and check the LUT data itself (collapsed steps, hue jumps).
- gd-originality: check names, titles, customs, objects and institutions against the setting's **period**, not only its culture.
- gd-ux-audit: "look-alike states" floor (every state side by side in grayscale and color-blind filters, stacked effects count as states); description covers accessibility.
- gd-core principle: a tool's output is where reading starts, not where it ends.

### Changed
- `system_map.py` works without config on Godot: autoloads holding state become owners, and classes they hold in typed vars become instance owners (both listed as notes). Exits 2 with a hint when it finds no state. Writers are split into **direct** and **via calls** (JSON schema 2: `direct_writers`, `via_calls`, `notes`, `shared_name`); `contested` counts direct writers only. A field name shared by several classes is marked ≈, and writes through a receiver typed as another class are no longer counted.
- Routing: "should we add X" goes to gd-design-review (removed from gd-core); dialogue whose worry is generic lines goes to gd-originality; look-alike states and color-blind checks go to gd-ux-audit.

## [0.5.0] - 2026-11-26

Shaders: multiply art by shader instead of drawing every variant, without breaking the art style.

### Added
- `gd-shaders`: what a shader is and what it can make for a small team; shader-or-draw test (same picture with X turned into Y); technique per style (palette-locked pixel, free-palette pixel, cel, painted, 3D rendered to sprites); what source assets must carry (region masks, reserved key colors, LUT rows, index maps); Workflow A plans the variants of an asset set and counts the drawings saved, Workflow B reviews and debugs shaders, ending with a rendered-screenshot check.
- `shader_audit.py` (gd-shaders): scans text shaders (Godot, GLSL, HLSL, WGSL) and a Godot project's texture filter settings. Problems: lookup samplers not filtered nearest, linear filtering in a pixel game, colors compared with `==`, literal output colors outside the palette, a linear project default with nothing setting nearest. Notes: key colors outside the palette, `mix`/`smoothstep`/modulate on the output, samplers without a filter hint, nearest set only in code. `--images` decodes PNGs (all color types, 1–16 bit, stdlib only) and reports pixels outside the palette and semi-transparent pixels. Palette from PNG (so a LUT texture works), `.hex`, `.gpl` or `.json`; settings in `gd.config.json` `shaders`.
- References: shader recipes (LUT palette remap, unit states, outline, dither dissolve, time of day as LUT rows, speaker dimming, stepped wind sway, water shimmer) and engine notes for Godot, Unity and the web.

### Changed
- gd-core routing and tools table; README table and tools list.

## [0.4.0] - 2026-11-26

Originality: stop the genre's stock answer in creative game work. Ideas from antialgorithm (MIT) adapted in our own words for games.

### Added
- `gd-originality`: name the default before choosing, separate player-facing conventions (keep) from identity defaults (move away), options that differ in kind with a reason from the game's own facts, per-layer guidance (hook, mechanics, twists, names, setting detail, props and asset subjects, art direction, UI, game text), "the escape becomes a default" list, check before showing.
- `moves_log.py` (gd-originality): per-game `ORIGINALITY.md` with a Defaults section and a Moves log; commands `init`, `list` (`--only defaults|moves|tags`, `--kind`, `--last`), `check`, `add` (refuses a banned match), `default`, `remove` (`--match` guards shifted line numbers). `check` matches a candidate by #tags (overlap) and words against the defaults and the last N moves and reports problems (`default`, `banned`, `repeat`) and notes (`old repeat`, `other layer`, `new tags`, `kind streak`, `theme streak`).
- Matching works across languages: NFKC (full/half width), lower case, Latin diacritics folded (Vietnamese typed without marks still matches), katakana folded to hiragana, Latin plural strip and prefix, Korean particles stripped from words and tags, kanji/katakana by character pairs; built-in English, Vietnamese and Korean stopwords plus per-game ones; the "banned:" prefix is configurable.
- Safe on real files: UTF-8 with or without BOM (kept on write), CRLF kept, translated headings matched exactly (a file with no known heading is refused, never written), comments and code fences ignored, numbered bullets read, link anchors not taken for tags, duplicate sections warned, moves ordered by date for the recency window, config in the design dir or the game root, separators ` · `, ` | `, `｜`, ` ・ `; malformed entries reported with their line; strict `gd.config.json` validation (unknown keys, wrong types, empty heading lists are errors, exit 2).
- References: common defaults by layer and genre (`game-defaults.md`), marks of default game text (`text-marks.md`).

### Changed
- gd-design-review conflict check names the genre default; gd-narrative-design beat sheet checks the twist kinds already used; gd-game-analysis feeds competitors' signature moves into the Defaults; gd-go-to-market checks the "one thing that is different" against the defaults; gd-core routing, tools table and design dir table; rules block item 8.

## [0.3.0] - 2026-10-30

Fit for non-Godot games and lessons from using the skills on a real project; ideas from awesome-gamedev-agent-skills (Apache-2.0) adapted in our own words.

### Added
- `gd-prototype`: one-question prototype brief, throwaway vs keep, timebox, instrumenting, keep/kill/refactor criteria written and dated before building, targeted self-test sessions, familiarity vs loop fatigue, bots and AI agents as testers (what each can and cannot judge), rule switches with a parity baseline, keep-means-rewrite. Template `prototype-brief.md`.
- `docs_check.py` (gd-core): STATE one page (size, long lines, in-progress and session-log counts, headings configurable for any language), duplicate decision IDs, generated decision index (`--fix`, keeps a translated header), Supersedes links, STATE vs ROADMAP stage drift.
- `system_map.py`: TypeScript/JavaScript profile (interfaces/types/classes as owners; aliases from annotations, `as` casts, imports of an exported state binding, config; `call_depth` hops, default 1; method calls never resolve to free helpers; reset/load functions and test files skipped), `--json`, `--language`.
- `dialogue_audit.py`: story flags kept in any code or data (`flag_sources`, `flag_set_patterns`, `flag_read_patterns`), with or without `.dialogue` files.
- `economy_sim.py growth` (exponential cost curves: doubling interval, explosion warning), `curve --band`, `--json` on every command.
- Decision cards (gd-core `references/decision-cards.md`), used by gd-pipeline gate reviews and gd-unstuck; ROADMAP template "Pending decisions".
- gd-economy-balance `references/genre-levers.md`: tower defense, RPG stats, roguelike loot, card games, survival/crafting, idle/prestige; bot harness on the real rules.
- gd-playtest: go/no-go criteria dated before the first tester, non-human testers table, seeds and run report codes, blind human scoring for taste choices.
- gd-ux-audit: relayouts start from reference-game lineages; measurable floors (text size, contrast, touch targets, flashing, localization room, feedback size).
- gd-pacing-progression: sawtooth rules and beats as data, Introduce → Develop → Twist → Test, unlock reachability check.
- gd-narrative-design: structure cost (linear → full routes), apply choice effects on the choice, Workflow D canon lint.
- gd-production-plan: production method per asset kind decided by Concept, no-budget risk check, cut triage.
- Steam timing traps and itch.io draft advice in steam-notes; README sections on other agents and complementary engine skill sets.

### Changed
- Every skill has a "When not to use" section naming the sibling skill.
- Minimum Python is now 3.10 (3.9 is end-of-life and no longer available on current CI runners); CI runs on a pinned ubuntu-24.04.
- Check-script contract for every script: `--json`, `--strict` where it applies, exit 0 ok / 1 problems / 2 target missing. `dialogue_audit.py` now exits 1 on broken jumps.
- `tools/validate.py`: frontmatter must be exactly name + description; description must say when to use; "When not to use" required; unknown `gd-*` names, orphan files, unresolved backticked paths, routing and README coverage, README skill count; SKILL.md over 500 lines is an error; `--root` for tests.
- Gate 2 counts targeted self-test sessions; Pre-production adds an art bible, an asset manifest and blind style scoring; DECISIONS template carries the generated index; STATE names the history file; rules block runs `docs_check.py` and routes prototypes.

## [0.2.1] - 2026-10-26

### Added
- `tools/install.py --agents`: also install the skills into `<target>/.agents/skills`, so agents that read that folder never run an older hand-copied version.
- The rules block goes into `AGENTS.md` when `CLAUDE.md` imports it (`@AGENTS.md`); an old block in `CLAUDE.md` is removed. One rules file for Claude Code, Codex and other agents.

## [0.2.0] - 2026-10-12
### Added
- `gd-pipeline`: 10-stage studio pipeline (Spark → Launch) with written gates, commercial and business tracks, stage debt, gate review verdicts, and a beginner "guide me" mode that gives one step at a time. Glossary for first-time developers.
- `gd-production-plan`: scope inventory, estimates labeled MEASURED / ESTIMATED / GUESS, buffers, MoSCoW cut workflow, milestones, risk register, money runway, re-estimation; template.
- `gd-go-to-market`: positioning, hook tests, store page timing and checklist, audience building, demos and festivals, launch plan and checklist, business setup (name, store account, tax, licenses, disclosures, publisher); dated Steam notes; marketing plan template.
- Design dir template `ROADMAP.md`; `Stage:` line in STATE.md; "Business targets" section in PROJECT.md.

### Changed
- `gd-core` routes to the new skills and sets up ROADMAP.md; `gd-status` reports the stage and ticks gate items; `gd-design-review` checks stage fit; the CLAUDE.md rules block adds the stage rule.

## [0.1.0] - 2026-10-09
### Added
- 12 `gd-*` skills: core (router + project setup), status, design-review, unstuck, feature-spec, feature-audit, narrative-design, economy-balance, pacing-progression, ux-audit, playtest, game-analysis.
- Per-game design dir convention: `docs/design/{PROJECT,STATE,DECISIONS,SYSTEMS}.md` and `gd.config.json`.
- Tools: `system_map.py` (who writes/reads state, impact, diff), `dialogue_audit.py` (Dialogue Manager), `economy_sim.py` (Monte Carlo + ×1.2 curve).
- `tools/install.py` (install into a repo or globally, initialize the design dir, insert the rules block into CLAUDE.md), `tools/validate.py`, regression tests with a small Godot fixture.
- Minimal GitHub Actions CI (one Ubuntu job on Python 3.9, path-filtered, cancel-in-progress, 5-minute cap), `.editorconfig`, `.gitignore`, `.gitattributes` (LF).

### Fixed
- `install.py` crashed on Python 3.9 (`Path.write_text(newline=)` requires 3.10).
