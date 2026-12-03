# The review loop: sheets, owner sign-off, stop rule

The owner decides what the game looks like. The agent's job is to make that decision quick and well informed: a picture to look at, a plain question, a recommendation, and an honest list of what is still weak.

## Contents
- [Comparison sheets](#comparison-sheets)
- [In-engine captures](#in-engine-captures)
- [Asking the owner](#asking-the-owner)
- [Reading the answer](#reading-the-answer)
- [Metrics in a review](#metrics-in-a-review)
- [Stop rule](#stop-rule)
- [Delegated work](#delegated-work)
- [Records](#records)

## Comparison sheets
- One sheet per question. Columns are options, rows are whole-number zooms (1x and the game's zooms; add x4-x6 for faces and small props). `compare_sheet.py` builds it.
- The current version is the first column when one exists, so the owner compares against what ships now.
- 2-4 options, each with one real difference the owner can see at 1x. If two options differ in under 1 % of their pixels, the sheet fails (exit 1): drop one.
- Same background for all columns; repeat the sheet on the game's ground colour if contact or outlines matter.
- Do not mix many variables in one round: one built version plus a sheet of variations of one thing.
- Under each letter, one plain line of what differs, plus measured numbers if they help (colour count, orphans per thousand, dark-pixel share), with how they were measured.
- Keep sheets: every decision links to the sheet that produced it.

## In-engine captures
- Capture every target resolution (for example 1920x1080 and 1280x800). Problems show at one size and not the other: wrapping text, markers lost, pixels too small.
- Capture the real scene with the real HUD, the asset among its neighbours. An asset can pass alone and fail in composite, and the reverse: test both.
- Anything that moves gets a clip, a GIF or a runnable build. Stills misled in both directions: smoke looked like a grey stick in a still and fine in motion; a torch looked fine in a still and floated in motion.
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

## Records
- Each art decision: the sheet, the options, the owner's pick and reason, what it overturns, the recipe. Sync the art rules in the same step.
- After a large art job, clean up stale numbers, coordinates and temporary notes in docs and code comments in a separate commit: stale numbers mislead the next agent.
