---
name: gd-pose-ref
description: Finds pose reference images (Pinterest first, through a signed-in browser tool or images the user saves) and reads them into pose numbers - hand spacing on a shaft, hand heights, weapon angle, torso turn, knee bend, stride - with a numbered contact sheet (contact_sheet.py) and min, median and max ranges (pose_ranges.py) to pour into a 3D pose or animation config and a checker's bands. References are for the eye only and never go into an image or video model. Use when a new motion or weapon needs a pose (two-hand spear, bow draw, crossbow, sword and shield, run cycle, hit reaction), when a 3D pose looks wrong and nobody can say why, or when the user shares reference images (any language). Not for drawing or reviewing the pixel art itself (gd-pixel-art) or shader variants (gd-shaders).
---

# GD Pose Ref — look at real bodies, keep the numbers

A pose built from memory goes wrong in ways that are hard to name: two hands bunched on a shaft read as
"three arms", a bow arm floats, a runner leans like a statue. The cure is to look at real people doing
the motion, and to write down what they do as numbers a rig, a pose library and a checker can use.

Two rules sit above everything else:
- **References are for the eye only.** Images found here are never fed to an image or video model (no
  img2img, no reference image, no style reference, no first or last frame, no ControlNet or pose map
  extracted from them), never committed to the game repo, never traced, never copied line for line.
  The output of this skill is numbers and notes, not pictures.
- **A range from many bodies, not one striking photo.** One image carries one person's habit and one
  photographer's drama; 10-30 usable images give a range the pose can sit inside.

## Sources of truth (read first)
- The game's camera and facing (art bible, `DECISIONS.md`): which views count, which way figures face
  before a flip.
- The project's pose data: rig targets, pose library, animation config, the checker's bands. Numbers
  from this skill land there, never as constants scattered in code.
- Earlier pose cards for the same rig: a new motion must agree with the grip and proportions already
  approved.

## Tools
`<skill_dir>` is the directory containing this skill. Scripts use only the standard library; with Pillow
installed `contact_sheet.py` also reads JPEG and WebP (without it, PNG only). Every option and check is
in each script's docstring.
```bash
python -I <skill_dir>/scripts/contact_sheet.py <refs>/pose/spear-guard/sheet.png <refs>/pose/spear-guard/ --grid 8 --mirror 3,7
python -I <skill_dir>/scripts/pose_ranges.py <refs>/pose/spear-guard/pose_notes.json --view side,three_quarter
```
- `contact_sheet.py` numbers every image, prints its source URL from `sources.json`, draws optional
  height bands (`--grid N`) and mirrors chosen images so every figure faces the same way. Problems
  (exit 1): `unreadable`, `bad-sources`; notes (exit 1 only with `--strict`): `no-sources-file`,
  `no-source`, `small`, `too-many`.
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

## 1. Workflow — from a motion to numbers in the config

1. **Name the topic, one pose phase at a time.** "Spear guard", "spear thrust end", "bow full draw",
   not "spear". Write which measures matter for it (for a two-hand weapon: grip spacing, hand heights,
   weapon angle, torso turn; for a run: lean, stride, knee bend). Mixed phases give useless ranges.
2. **Find 10-30 images** ([references/finding-references.md](references/finding-references.md)):
   - Route 1, automatic: a signed-in browser tool (Claude in Chrome, or the Claude desktop app's
     browser pane). Read that tool's own skill (`chrome-browser` or `built-in-browser`) before the
     first browser step. Search Pinterest with the terms for the pose type, open pins one by one for
     the large image, human pace, no bulk download (Pinterest forbids scraping). Never sign in for the
     user, never type a password; at a sign-in wall or captcha, stop and ask.
   - Route 2, manual: no browser tool (tell the user one can be installed, and go on) or the user
     prefers it. Give the user the search terms and the usability rules; they save the images and
     their page URLs into the topic folder.
   - Keep side and three-quarter views, whole figure and both hands, real bodies over stylised art;
     several people and sources.
3. **Save with sources, outside git.** One folder per topic in the project's reference store (not the
   game repo), `sources.json` from [templates/sources.json](templates/sources.json): page URL, poster
   when shown, date, note.
4. **Make the sheet.** `contact_sheet.py` on the folder, `--mirror` the figures facing the other way,
   `--grid 8` for heights. Fix the `no-source` notes before reading.
5. **Read each image into `pose_notes.json`** ([templates/pose_notes.json](templates/pose_notes.json)):
   view, use, the measures in body units, one sentence on what makes the pose read. Definitions,
   rulers and the reading error: [references/reading-poses.md](references/reading-poses.md). Leave a
   measure out when it cannot be read; never guess to fill a cell.
6. **Summarise.** `pose_ranges.py --view <the game's views>`; resolve every problem; a measure with
   `few-samples` needs more images, a very wide range means two poses mixed (split the topic).
7. **Pour into the project.** Key poses start from the median; in-betweens and variants spread inside
   the range; the checker gets [min, max] widened by the reading error (about ±0.1 of a ratio, ±10°).
   Record it in a pose card ([templates/pose-card.md](templates/pose-card.md)): ranges, which config
   keys took which values, lessons, what is still open.
8. **Check the result by eye.** Render or capture the posed figure at game size next to the sheet
   (the sheet is a study aid, so this comparison stays in a scratch folder). When it still reads wrong,
   name the measure that is off and read more images for it; do not nudge numbers by feel.

A 3D pose that "looks wrong" with no reason given: run steps 1-6 for that pose, then compare its current
values against the ranges; the measures outside the range are the reason.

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
| Scraping a whole Pinterest feed | Pins opened one by one, 10-30 kept |
| Images committed next to the game's art | Reference store outside git; only the pose card and numbers go in |
