---
name: gd-pose-ref
description: Finds pose reference images and reads them into pose numbers - hand spacing on a shaft, hand heights, weapon angle, torso turn, knee bend, stride - in three phases that keep images out of the agent's context until filtered - collect pin links in a signed-in browser with a JS snippet (no screenshots), fetch them outside the repo with a capped, paced script once the user agrees, then triage on numbered contact sheets and read a few picks in detail, about six image reads a session. Ends in min, median and max ranges (pose_ranges.py) and a pose card for a 3D pose or animation config and a checker. References are for the eye only, never fed to an image or video model. Use when a new motion or weapon needs a pose (two-hand spear, bow draw, crossbow, sword and shield, run cycle, hit reaction), when a 3D pose looks wrong and nobody can say why, or when the user shares reference images (any language). Not for drawing or reviewing the pixel art (gd-pixel-art) or shader variants (gd-shaders).
---

# GD Pose Ref — look at real bodies, keep the numbers

A pose built from memory goes wrong in ways that are hard to name: two hands bunched on a shaft read as
"three arms", a bow arm floats, a runner leans like a statue. The cure is to look at real people doing
the motion, and to write down what they do as numbers a rig, a pose library and a checker can use.

Three rules sit above everything else:
- **References are for the eye only.** Images found here are never fed to an image or video model (no
  img2img, no reference image, no style reference, no first or last frame, no ControlNet or pose map
  extracted from them), never committed to the game repo, never traced, never copied line for line.
  The output of this skill is numbers and notes, not pictures.
- **A range from many bodies, not one striking photo.** One image carries one person's habit and one
  photographer's drama; 10-30 usable images give a range the pose can sit inside.
- **Get the images onto disk first, look last.** Every image the agent looks at costs context (a
  screenshot, a zoomed pin, a raw photo); a session that browses by eye fills the window and compacts
  again and again. Links are collected as text, files are fetched by a script, and the eye reads only
  numbered sheets of filtered images, under a budget (section 1).

## Sources of truth (read first)
- The game's camera and facing (art bible, `DECISIONS.md`): which views count, which way figures face
  before a flip.
- The project's pose data: rig targets, pose library, animation config, the checker's bands. Numbers
  from this skill land there, never as constants scattered in code.
- Earlier pose cards for the same rig: a new motion must agree with the grip and proportions already
  approved.

## Tools
`<skill_dir>` is the directory containing this skill. Scripts use only the standard library; with Pillow
installed `contact_sheet.py` also reads JPEG and WebP (without it, PNG only; images from Pinterest are
mostly JPEG, so install Pillow for this skill). Every option and check is in each script's docstring.
```bash
# COLLECT: paste scripts/collect_pins.js into the browser tool's JavaScript call on a search page, then
python -I <skill_dir>/scripts/fetch_refs.py <refs>/pose/spear-guard/queue.json --add -   # batch on stdin
# FETCH: show the dry-run line to the user, fetch after a yes
python -I <skill_dir>/scripts/fetch_refs.py <refs>/pose/spear-guard/queue.json --dry-run
python -I <skill_dir>/scripts/fetch_refs.py <refs>/pose/spear-guard/queue.json --max 30
# READ: triage sheets (20 small cells each), then a detail sheet of the kept ones
python -I <skill_dir>/scripts/contact_sheet.py <refs>/pose/spear-guard/triage.png <refs>/pose/spear-guard/raw/ --drop-small --near-dup 5
python -I <skill_dir>/scripts/contact_sheet.py <refs>/pose/spear-guard/detail.png <refs>/pose/spear-guard/raw/ --only 3,7,12,18,21,25 --cols 3 --cell 500x700 --grid 8 --mirror 7
python -I <skill_dir>/scripts/pose_ranges.py <refs>/pose/spear-guard/pose_notes.json --view side,three_quarter
```
- `scripts/collect_pins.js` (browser side, no screenshot): scrolls a search page a few times and returns
  one compact JSON batch: pin URL, the 736x image URL, alt text; `"wall": true` on a sign-in wall.
- `fetch_refs.py` merges batches into `queue.json` (`--add`), then downloads at most `--max` (default 30,
  cap 100) new images per run, at least 1 s apart, skipping pins and bytes already fetched, into
  `raw/` with `raw/sources.json`; one summary line. Problems: `failed`, `rate-limited` (HTTP 429 or three
  failures in a row stops the run); note `small`. A folder inside a git repo exits 2.
- `contact_sheet.py` numbers every image by its place in the folder (the number never changes when
  images are left off), 20 per sheet, no side over 1600 px; `--only` for the kept numbers,
  `--drop-small`, `--near-dup` (average hash), `--grid N` height bands, `--mirror` to face one way.
  Problems: `unreadable`, `bad-sources`; notes: `no-sources-file`, `no-source`, `small`, `too-many`.
- `pose_ranges.py` gives n, min, median, max per numeric measure with the image numbers, and counts for
  named measures (where a hand sits, which leg leads). Problems: `not-a-number`, `out-of-range` (a unit
  mix-up), `bad-value`; notes: `unknown-measure`, `few-samples` (under 3 poses).

## When not to use
- Drawing, pixelizing, rendering or reviewing the sprite or frames → `gd-pixel-art`. This skill comes
  before it: the pose numbers feed the rig or the drawing; the art review stays there.
- Recolors, unit states, time-of-day variants by shader → `gd-shaders`.
- Choosing an art direction, or a less generic look for a unit → `gd-originality`.
- Whether players can read an attack or a state on screen → `gd-ux-audit`, then `/gd-playtest`.
- How many motions the game needs, animation budget → `/gd-production-plan`.

## 1. Workflow — collect, fetch, read, then numbers in the config

**Image budget per session: at most 6 image reads** (a browser screenshot, a sheet, a single image each
count as one): 1-2 triage sheets and up to 4 detail sheets or images. Never open the raw images one by
one, never zoom into pins in the browser. When a topic needs more looks (40+ images, several phases),
hand the reading to a subagent: give it the folder, the sheets' paths, `reading-poses.md` and the
measures to read; it writes `pose_notes.json` and returns only the `pose_ranges.py` table. The result of
a session is files (queue, sources, notes, pose card), not a conversation about pictures.

0. **Name the topic, one pose phase at a time.** "Spear guard", "spear thrust end", "bow full draw",
   not "spear". Write which measures matter for it (for a two-hand weapon: grip spacing, hand heights,
   weapon angle, torso turn; for a run: lean, stride, knee bend). Mixed phases give useless ranges.
   Make the topic folder in the project's reference store, outside the game repo:
   `<refs>/pose/<topic>/`.

**Phase A — COLLECT (text only, no image in context).**
1. With a signed-in browser tool (Claude in Chrome, or the Claude desktop app's browser pane; read that
   tool's own skill, `chrome-browser` or `built-in-browser`, before the first browser step): open the
   Pinterest search for 3-5 terms of the topic
   ([references/finding-references.md](references/finding-references.md#search-terms-by-pose-type)),
   one at a time. On each page run `scripts/collect_pins.js` through the tool's JavaScript call, and pipe
   the returned batch into `fetch_refs.py <topic>/queue.json --add -`. At most one screenshot in the
   whole phase, and only if the snippet's result is puzzling.
2. `"wall": true` or no pins: a sign-in wall or captcha. Stop and ask the user; never sign in, never
   type a password or code.
3. No browser tool: tell the user one can be installed and go on with route 2 (the user saves images
   into `raw/`, or pastes pin and image URLs that go into the queue the same way).

**Phase B — FETCH (a script, nothing printed but one line).**
4. `fetch_refs.py <topic>/queue.json --dry-run`, then ask the user before downloading, with that line:
   how many images, from which hosts, about how many MB. Each run needs its own yes.
5. `fetch_refs.py <topic>/queue.json` (default 30 a run, paced). A `rate-limited` line ends the
   fetching for today. `raw/sources.json` now names the pin page, query and date of every file.

**Phase C — READ (filter, then look).**
6. **Triage sheet.** `contact_sheet.py <topic>/triage.png <topic>/raw/ --drop-small --near-dup 5`:
   20 numbered cells a sheet. One read per sheet: keep or drop each number by the usability rules
   (view, whole figure and weapon, real body, one clear phase) and write the decision into
   `pose_notes.json` under `triage` ([templates/pose_notes.json](templates/pose_notes.json)). Do not
   read numbers from the triage sheet; it is too small for hands.
7. **Detail sheets.** `contact_sheet.py <topic>/detail.png <topic>/raw/ --only <kept> --cols 3 --cell
   500x700 --grid 8 --mirror <facing away>`: six kept images a sheet, big enough for hands and the
   shaft. Read each image into `pose_notes.json`: view, use, the measures in body units, one sentence on
   what makes the pose read. Definitions, rulers and the reading error:
   [references/reading-poses.md](references/reading-poses.md). Leave a measure out when it cannot be
   read; never guess to fill a cell.
8. **Summarise.** `pose_ranges.py --view <the game's views>`; resolve every problem; a measure with
   `few-samples` needs more images (another collect and fetch round, not more looks at the same ones),
   a very wide range means two poses mixed (split the topic).
9. **Pour into the project.** Key poses start from the median; in-betweens and variants spread inside
   the range; the checker gets [min, max] widened by the reading error (about ±0.1 of a ratio, ±10°).
   Record it in a pose card ([templates/pose-card.md](templates/pose-card.md)): ranges, which config
   keys took which values, lessons, what is still open. Paths to the folder and sheets, never images.
10. **Check the result by eye.** Render or capture the posed figure at game size next to one detail
   sheet (a scratch file, outside the repo; it counts toward the six reads). When it still reads wrong,
   name the measure that is off and read more images for it; do not nudge numbers by feel.

A 3D pose that "looks wrong" with no reason given: run steps 0-8 for that pose, then compare its current
values against the ranges; the measures outside the range are the reason.

**Fair use of the site.** Collecting reads only what the user's own signed-in page already shows, a
few scrolls per query and a handful of queries per topic; downloads are capped per run, paced, never
repeated for a file already held, and stop at the first sign of rate limiting. No liking, saving,
following or commenting with the user's account. The images are private study material: not
redistributed, not committed, not used to train or prompt any model. If the user or the site says no,
switch to route 2.

## 2. Worked example (generic)
Two-hand spear guard: hands bunched together in front of the chest read as "three arms" at game size.
The references put the rear hand at the hip near the butt, the front hand reaching forward, the hands
about 1-1.5 shoulder widths apart, the torso turned along the shaft; standing at rest is often one hand
with the butt grounded, a separate topic. Full numbers and how they went into the rig and the checker:
[references/reading-poses.md](references/reading-poses.md#worked-example-two-hand-spear-grip).

## 3. Anti-patterns
| Instead of | Do |
|---|---|
| Posing from memory, then adjusting by feel until it "looks fine" | Read 10-30 references into ranges first; adjust only toward a range |
| One beautiful reference copied closely | A range over many bodies; the striking image is one sample |
| Feeding a reference into an image or video model to "match the pose" | Numbers only; references never leave the eye-only folder |
| Front views for a two-hand grip | Side and three-quarter views; front views marked `use: false` |
| Ratios measured in pixels, or in foreshortened shoulders | Body units, with the head as the ruler in side views |
| Guard and thrust in one topic | One topic per phase |
| Browsing Pinterest by screenshot and zooming into each pin | `collect_pins.js` returns the links as text; the eye waits for the sheets |
| Opening the downloaded images one by one | One triage sheet per 20 images, then detail sheets of the kept numbers only |
| Reading 40 images in the main session until it compacts | A subagent reads the sheets and returns the ranges table |
| Scraping a whole feed, or one big download | A few scrolls per query, 30 a run after the user's yes, paced, stop at rate limits |
| Images committed next to the game's art | Reference store outside git; only the pose card and numbers go in |
