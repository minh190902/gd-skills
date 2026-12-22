# The review loop: sheets, owner sign-off, stop rule

The owner decides what the game looks like. The agent's job is to make that decision quick and well informed: a picture to look at, a plain question, a recommendation, and an honest list of what is still weak.

## Contents
- [Reviewing images](#reviewing-images)
- [Fresh reviewer before the owner](#fresh-reviewer-before-the-owner)
- [Revising an approved version](#revising-an-approved-version)
- [Comparison sheets](#comparison-sheets)
- [In-engine captures](#in-engine-captures)
- [No-drift check](#no-drift-check)
- [Asking the owner](#asking-the-owner)
- [Reading the answer](#reading-the-answer)
- [Metrics in a review](#metrics-in-a-review)
- [Stop rule](#stop-rule)
- [Delegated work](#delegated-work)
- [Records](#records)

## Reviewing images
Use this whenever images are judged: your own before showing them, someone else's, or a set of versions handed over for a verdict. Reviewers (people and models alike) fail in four repeatable ways: they report defects that are not in the image, they fault a feature that both versions share, they pick the older version and praise the very flaw that was fixed, and they describe a symptom ("speckle") without finding its cause (a broken grid). A harsher review is not a better one: catching more flaws is worth little if approved art no longer passes.

**Procedure**
1. **Sort the inputs.** For each asset, find the baseline: the version the owner marked approved or current, taken from the branch that ships (the real target branch; a local copy of it can be behind or ahead). If none is marked, ask, or treat the review as having no baseline. Group versions of the same asset together.
2. **Diff every version pair.** `compare_sheet.py sheet.png baseline.png other.png --diff` (text or `--json`; both print the changed share and box). Read the changed share and the box first. Several assets with the same set of states: one grid, `--cols N --diff`, approved state first in each row. Review only inside the changed region; everything outside it is shared and cannot decide between the versions. 0 % changed means the versions are the same image: say so. Decide "same" or "different" by these numbers, never by reading a scaled-down sheet: a model looking at a 3-column sheet reported a different scarf and collar where 0 pixels differed.
3. **Run the checker on every image.** `pixel_check.py` (with `--scale N` for captures at zoom N). Report causes before symptoms:

   | What you see | Likely cause | Check |
   |---|---|---|
   | Speckle, noise, many single pixels, "orphans" | broken grid (non-integer resize, unfixed AI image) or smoothing | `non-uniform-grid`, `too-many-colors` note |
   | Soft or doubled edges, a halo | semi-transparent pixels, linear filtering | `partial-alpha`; `shader_audit.py` (gd-shaders) |
   | Muddy colour, "off" shading | too many colours, colours outside the palette | `too-many-colors`; `shader_audit.py --images` |
   | Blur only in captures | sub-pixel position, non-integer zoom, filtering in the engine | `pixel_check.py --scale N` on the capture |
   | Grid problem only where UI text sits | text drawn at screen resolution | `--ignore-box` over the UI, or capture without it |

4. **Locate and verify each defect.** Write where it is (x,y in art pixels, or a named region such as "left cheek", "roof ridge, right third"), crop that region, zoom x4-x6, and confirm the pixels are there. With a version pair, check whether the same pixels exist in the other version (the diff mask says so). If you cannot point to it, or it is identical in both versions while you blame only one, drop it.
5. **Classify.**
   - Blocking: reads as a different object (a scar, a blemish, a tear, a hole, a stain), floats or lacks ground contact, wrong size against the person ruler, a broken grid or semi-transparent pixels, breaks the family's voice (shading recipe, outline, brightness band), unreadable at game size.
   - Watch: a matter of taste or polish that does not change what the player reads.
   - When unsure between the two, it is blocking if a player would misread the object.
6. **Decide per version pair, in words:** "B fixes X at (x,y); A still has it" or "B changes Y; ask the owner". If the verdict prefers the older version, name the flaw the newer one introduced and where; if you cannot, the verdict is inverted.
7. **Report.** Baseline differences as questions; "no blocking issue" when there is none (expected for approved art).

**Findings format**
```
<asset> — baseline <file or none> · diff <changed %, box> · checker <codes or clean>
Blocking: <defect> @ <x,y or region> (verified at x<zoom>; in baseline: yes/no) | none
Watch: <defect> @ <x,y or region> | none
Questions for the owner: <difference from the baseline, plainly> | none
Verdict: ship <version> | fix <what> | ask
```

## Fresh reviewer before the owner
The agent that made the art stops seeing its flaws, and the owner ends up finding them. Before the first sheet of a new asset or family goes out, one agent that did not work on it looks first.
1. **Give it the images, not your opinion:** the art at 1x and at x8-x10, the approved sibling, the family's eye checklist and the owner's past rejections. Leave out what you think is weak or fixed.
2. **Ask for the worst three problems,** as a picky art director would, each with a location, following the procedure above. "No blocking issue" is a valid answer.
3. **Check every finding yourself** on a zoomed crop before acting. A reviewer's claim is input, not an order: reviewers invent defects.
4. **Fix the worst confirmed one, then compare blind:** a fresh agent gets old and new as A and B in random order, without being told which is new. Keep the new version only if it wins; a tie keeps the old one.
5. **Two rounds at most,** then send it with the weak points listed. The blind pick decides what goes on the sheet; the owner still decides what ships.

Skip this for a one-spot fix or a recolour: `--diff` and the checker are enough.

## Revising an approved version
When the owner likes a version and asks for changes, everything they did not mention is approved.
1. **List the marks:** each requested change with its region on the approved image (x,y box or named part). A picture the owner drew on is the best brief: "change only what is marked". If a mark is unclear, ask.
2. **Edit that version.** Do not rebuild it from the raw source and do not improve other parts along the way; list other ideas in the message.
3. **Write to a new folder** and leave the approved files in place, so old and new can be compared.
4. **Prove it:** with `--diff`, the changed box lies inside the marked region. With several marks, one box spans them all: `--crop` to each unmarked part and expect 0 changed pixels. There the tool's `near-identical` problem (exit 1) is the result you want.
5. A change that must spill over (an outline or shadow next to the mark) is named in the message.

## Comparison sheets
- One sheet per question. Columns are options, rows are whole-number zooms (1x and the game's zooms; add x4-x6 for faces and small props). `compare_sheet.py` builds it.
- The current version is the first column when one exists, so the owner compares against what ships now. Add `--diff` so a row shows exactly which pixels each option changed.
- 2-4 options, each with one real difference the owner can see at 1x. If two options differ in under 1 % of their pixels, the sheet fails (exit 1): drop one.
- Same background for all columns; repeat the sheet on the game's ground colour if contact or outlines matter.
- Do not mix many variables in one round: one built version plus a sheet of variations of one thing.
- Options differ where the owner will see them: two hairstyles 1-2 % apart, which headwear will cover anyway, are not a choice. Vary a feature that stays visible (the beard, for a person known by it).
- Keep the "before": save the current image before a change that overwrites it (a recolour through a shared base left nothing to set beside the new one). A column borrowed from another asset (another character's unit for scale) says so in its caption; a counterpart that does not exist yet is shown as missing, not replaced silently. A colour-only variant can reuse the render of the identical blocks instead of rendering again.
- A project's own sheet script builds only the sheet asked for (building every sheet's inputs broke old sheets once one input was removed) and checks that its font has every glyph it draws, as `compare_sheet.py` does: boxes in place of letters mean it has not.
- Under each letter, one plain line of what differs, plus measured numbers if they help (colour count, orphans per thousand, dark-pixel share), with how they were measured.
- One sheet per question can carry everything: options, `--diff`, an approved sibling as `--ref` (shown, never diffed or counted) and engine capture crops as `--append` rows at x1.
- Labels on the sheet are 1-4 characters of A-Z, 0-9 and `-` (the tool's bitmap font). The one-line difference per letter, in the owner's language, goes on the sheet with `--caption LABEL=TEXT` (a TrueType font that covers the language: `--font`) and in the message. Row names in a grid or strip get the same with `--row-caption LABEL=TEXT`.
- Say the zoom on the sheet when it differs by scene or board size at the same resolution: the owner judges size against what they will see.
- An object small in a large capture, or options that differ in one small feature (a brow, a mouth stroke): `--crop` to it before `--diff`, or the changed share is diluted below the near-twin threshold (a 300-px change of the line work was under 1 % of the image). The near-twin message gives the changed box to crop to; `box_pct` in the diff says how much of that box changed.
- Assets x states (burn stages of three houses, open and closed doors of a set): `--cols N`, one asset per row, approved state first, `--keep-rows N` to prove the foot line did not move.
- Animation strips: `--strip W` lays each strip's frames side by side (one row per strip) to check frame edges, anchor and colour per frame. Timing still needs a clip from the engine.
- Where sheets live: write them to a git-ignored scratch folder per round (for example `.tmp-<round>/`, or the folder the art rules name) and never commit them. Keep the sheet a decision cites: copy it into the project's approved-sheets folder, if it has one, when the decision is recorded, so every decision links to the sheet that produced it.

## In-engine captures
- Capture every target resolution (for example 1920x1080 and 1280x800). Problems show at one size and not the other: wrapping text, markers lost, pixels too small.
- Capture the real scene with the real HUD, the asset among its neighbours. An asset can pass alone and fail in composite, and the reverse: test both.
- An effect on a base asset (fire on a roof, smoke from a chimney) is judged where the engine places it: capture the scene with the effect at its real anchor. Composing the two by hand for a sheet hides anchor bugs. This skill ships no composite tool on purpose: if a still composite is needed, the project supplies it (its bake or preview script places the strip by the same anchor data the engine reads).
- Anything that moves gets a clip, a GIF or a runnable build. Stills misled in both directions: smoke looked like a grey stick in a still and fine in motion; a torch looked fine in a still and floated in motion.
- A diff of two captures is only meaningful when the frames match: animated effects pick a random frame per capture. The project needs a capture mode that freezes effects at a chosen frame (fixed seed, paused time); without one, diff the source art, not captures.
- Captures carry UI text drawn at screen resolution: skip it with `pixel_check.py --ignore-box` (or `ignore_boxes` in the capture folder's rule) rather than loosening `max_bad_cells`.
- Name and match the exact conditions: **season**, time of day, weather, lights on or off, zoom — and stamp those capture parameters onto the sheet. Never rely on a default capture preset without checking it: a default preset that loaded winter snow caused an entire round to compare summer assets on snow.
- Check that the capture shows what is under review: a capture mode that hides the HUD can also hide the margin, far layers or effects, and a layer shown only under some condition drops a new object without an error. Find the new object in the capture before judging it.
- An image that is not a real engine capture (a hand composite because the engine could not run, a test scene without the baked margins) says so on the sheet (`--caption`) and in the message, or is cropped to the part that is real.
- Art not yet wired into any screen has no real capture: show it in a test scene that loads it the way the game will (same zoom, background, layer), and say so on the sheet.
- Size against people: capture the object next to a person (a unit placed by the project's debug or test hook), or build a scale comparison sheet placing candidates beside real approved person and building sprites with a horizontal **person-head-height guide line** across the sheet (for example to verify canopy clearance or doorway height).

## No-drift check
Run it whenever the bake chain changes shape (layers split out, a step moved or refactored, a tool ported, or a new parameter added to an existing bake tool) and before new assets go through the changed chain. When adding a parameter (for example a sun-direction variant), the default value must produce byte-identical output across every existing asset or board (compare hashes before and after).
1. **Know where approved art differs from the raw source.** Diff each approved file against its raw render or original (`--diff`); write down where the differences sit (for example only inside the outline). Those are the hand or rule fixes the new chain must reproduce.
2. **Compare the inputs, not only the outputs.** Compare the new chain's inputs (block or layout data, settings) with those recorded for the approved job.
3. **Rerun an old job.** Render or bake one already-approved asset through the new chain: it must match the approved file with 0 changed pixels (hash or `--diff`). Any change is drift to fix first.
4. **A real scene is a baseline only when a rebake reproduces it.** Rebake the committed scene and diff it against the committed file first; a rebake drifted by about 12 % because later layers had never been baked in. When it does not match, bake both "before" and "after" from a scratch copy of the scene (same layout, new id) and compare those.

## Asking the owner
- Plain language: describe what the owner sees ("the roof is darker and the grass strip is gone"), never an internal code (`v3b`, "outline H", rule numbers, a file name) without that description. Owners stopped reviews to ask what codes meant.
- At most 4 questions per round, one topic each, the recommended option first with its reason.
- Options must really differ; near-identical options waste the owner's eye.
- Say what is still weak and what is not on the sheet, worst first.
- Tag claims: what the agent saw in an image, what it inferred, what it measured, what it estimated. A model reading a still is not an owner looking at the game.
- Batch: collect questions and ask in one round per topic, not one message per detail.

## Reading the answer
- The owner can overrule a rule the agent recommended; when that happens, record the new rule (for example "the palette lock applies to source art, run-time light is free colour") so later rounds follow it.
- Owners often name reference games for a quality bar; measure those games (colour count per sprite, speckle share, dark share) and bring the numbers back, but never copy their art or put them in prompts.
- "Looks fake" usually means a consistency or contact problem (scale, ground contact, shading recipe), not missing detail.
- "Too detailed" means remove colours and features until parts are just distinguishable.
- If the answer is unclear, ask once more with a smaller sheet rather than guessing.

## Metrics in a review
- Metrics are guards: regressions, broken grids, caps. They never approve art.
- A metric can prefer the worse image. A cleanliness metric (orphan pixels) scored a blotchy downscale at 0.5 per thousand against 4.5 for a proper pixel-fix, because blotches are clean. The eye saw the blotches.
- Set orphan and colour ceilings at the measured value of the approved asset + 1: they catch regressions, they do not certify quality.
- When an approved asset fails a metric, keep the failure visible and decide it with the owner. Do not tune the checker silently, and never deform approved art to pass: change the world around it or change the rule with a recorded reason.
- State measurement conditions: a night darkness share measured with fires lit and without differed by 8 points.
- A measurement that could not be made is "not measured", never a pass. A mouth-width check on a face whose moustache covered the mouth measured a tiny mouth and reported 0 problems; a family check run with a path that matched no family rule used the defaults and reported 0 problems. The project's checkers say what they could not measure (`pixel_check.py` stops on a `--match-as` that matches no rule and fails an image with nothing to check: `not-measured`).
- A lenient definition can invert a ranking: similarity over the intersection of silhouettes instead of the union, orphans by 4 neighbours (every 1-px diagonal counts), flicker over "same part" pixels only. Definitions for animation frames: [animated-units.md](animated-units.md#measuring-frames-honestly).
- Measure a metric at the stage it describes. An outline or voice metric measured on the final image, after the ground-contact step darkened the base, failed wide flat objects (banks, low roofs) whose long base dominates: measure before that step or skip the base rows, and record which.

## Stop rule
Exploration ends when it stops paying.
- After each round, count decisions made against detail tweaks. When tweaks dominate and the direction is locked, propose "stop experimenting, build for real" with an honest status (how many experiment assets are in the real game: often none).
- After the switch: merge the art work, move experiment code into the official tools with checks, put the assets into the real scenes, fix defects in place.
- Reopen experiments only when a hand-play gate fails because of art. Later art items (a new location, the cover, named characters) get one dedicated, owner-approved round each.
- Time-box each round before starting it, and cap retries of a failing step (for example 3) before escalating to the owner with what was tried.

## Delegated work
The brief, permissions in non-interactive runs, shell hygiene and the review of what comes back: [delegating.md](delegating.md).
- Work given to another agent or tool is visible to the owner: what was delegated, to what, and the result as files, not only a summary.
- The delegating agent reviews the result itself before showing it.
- Art made on a separate branch or in a parallel session ends with a hand-off note (decisions, files, caveats) and is merged on the owner's word.
- At the hand-off, run the project's full test suite once with the new art in place: new frames, states or files can switch engine code paths and break tests far from the art.
- Run the project's own art checkers on the variants as well as on the game folder, and again after every small fix; when a checker cannot be pointed at the scratch folder, write that in the hand-off note and run `pixel_check.py --match-as <family folder>/` so the variants get the family's rules.
- Several agents in one working tree: each writes to its own scratch subfolder (file names collide otherwise), and engine import or bake commands that scan the whole project run in the agent's own worktree, or they pick up another agent's unfinished files. Review your own changes file by file (`git diff <file>`, not the whole status); a test that fails on a shared file another agent is still editing is not yours to fix: name it, run the tests in your own worktree, or give the project's checker the names of the assets you changed so it checks only those.
- If wiring that was asked for cannot be done (out of scope, or the owner or a permission refused it), do not half-apply it: show the measured effect without it and name the exact change needed (file, setting, value).

## Records
- Each art decision: the sheet, the options, the owner's pick and reason, what it overturns, the recipe. Sync the art rules in the same step.
- After a large art job, clean up stale numbers, coordinates and temporary notes in docs and code comments in a separate commit: stale numbers mislead the next agent.
