# The review loop: sheets, owner sign-off, stop rule

The owner decides what the game looks like. The agent's job is to make that decision quick and well informed: a picture to look at, a plain question, a recommendation, and an honest list of what is still weak.

## Contents
- [Reviewing images](#reviewing-images)
- [Comparison sheets](#comparison-sheets)
- [In-engine captures](#in-engine-captures)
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
2. **Diff every version pair.** `compare_sheet.py sheet.png baseline.png other.png --diff` (text or `--json`; both print the changed share and box). Read the changed share and the box first. Several assets with the same set of states: one grid, `--cols N --diff`, approved state first in each row. Review only inside the changed region; everything outside it is shared and cannot decide between the versions. 0 % changed means the versions are the same image: say so.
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

## Comparison sheets
- One sheet per question. Columns are options, rows are whole-number zooms (1x and the game's zooms; add x4-x6 for faces and small props). `compare_sheet.py` builds it.
- The current version is the first column when one exists, so the owner compares against what ships now. Add `--diff` so a row shows exactly which pixels each option changed.
- 2-4 options, each with one real difference the owner can see at 1x. If two options differ in under 1 % of their pixels, the sheet fails (exit 1): drop one.
- Same background for all columns; repeat the sheet on the game's ground colour if contact or outlines matter.
- Do not mix many variables in one round: one built version plus a sheet of variations of one thing.
- Under each letter, one plain line of what differs, plus measured numbers if they help (colour count, orphans per thousand, dark-pixel share), with how they were measured.
- One sheet per question can carry everything: options, `--diff`, an approved sibling as `--ref` (shown, never diffed or counted) and engine capture crops as `--append` rows at x1.
- Labels on the sheet are 1-4 characters of A-Z, 0-9 and `-` (the tool's bitmap font). The one-line difference per letter, in the owner's language, goes on the sheet with `--caption LABEL=TEXT` (a TrueType font that covers the language: `--font`) and in the message.
- Say the zoom on the sheet when it differs by scene or board size at the same resolution: the owner judges size against what they will see.
- An object small in a large capture: `--crop` to it before `--diff`, or the changed share is diluted below the near-twin threshold.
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
- Name the conditions: time of day, lights on or off, zoom.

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

## Stop rule
Exploration ends when it stops paying.
- After each round, count decisions made against detail tweaks. When tweaks dominate and the direction is locked, propose "stop experimenting, build for real" with an honest status (how many experiment assets are in the real game: often none).
- After the switch: merge the art work, move experiment code into the official tools with checks, put the assets into the real scenes, fix defects in place.
- Reopen experiments only when a hand-play gate fails because of art. Later art items (a new location, the cover, named characters) get one dedicated, owner-approved round each.
- Time-box each round before starting it, and cap retries of a failing step (for example 3) before escalating to the owner with what was tried.

## Delegated work
- Work given to another agent or tool is visible to the owner: what was delegated, to what, and the result as files, not only a summary.
- The delegating agent reviews the result itself before showing it.
- Art made on a separate branch or in a parallel session ends with a hand-off note (decisions, files, caveats) and is merged on the owner's word.
- Before the hand-off, run the project's full test suite with the new art in place: new frames, states or files can switch engine code paths and break tests far from the art.
- Run the project's own art checkers on the variants as well as on the game folder, and again after every small fix; when a checker cannot be pointed at the scratch folder, write that in the hand-off note and run `pixel_check.py --match-as <family folder>/` so the variants get the family's rules.
- Several agents in one working tree: each writes to its own scratch subfolder (file names collide otherwise), and engine import or bake commands that scan the whole project run in the agent's own worktree, or they pick up another agent's unfinished files.
- If wiring that was asked for cannot be done (out of scope, or the owner or a permission refused it), do not half-apply it: show the measured effect without it and name the exact change needed (file, setting, value).

## Records
- Each art decision: the sheet, the options, the owner's pick and reason, what it overturns, the recipe. Sync the art rules in the same step.
- After a large art job, clean up stale numbers, coordinates and temporary notes in docs and code comments in a separate commit: stale numbers mislead the next agent.
