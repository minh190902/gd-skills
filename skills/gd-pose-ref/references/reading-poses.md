# Reading poses into numbers

How to turn numbered contact sheets into `pose_notes.json`, then into ranges a pose config and a
checker can use. Reading is by eye on the sheets; the scripts fetch, number, filter and summarise.

## Contents
- [Triage, then detail: the look budget](#triage-then-detail-the-look-budget)
- [Rulers: measure in body units](#rulers-measure-in-body-units)
- [The measures](#the-measures)
- [Reading one image](#reading-one-image)
- [From ranges to config and checker](#from-ranges-to-config-and-checker)
- [Worked example: two-hand spear grip](#worked-example-two-hand-spear-grip)
- [Common misreadings](#common-misreadings)

## Triage, then detail: the look budget
Each look at an image costs context, so the reading is planned as a few looks at sheets, about six a
session:

| Look | Sheet | What is decided | Written to |
|---|---|---|---|
| 1-2 | triage, 20 cells of about 240x320 (`contact_sheet.py ... --drop-small --near-dup 5`) | keep or drop each number: view, whole figure and weapon, real body, one phase, facing (for `--mirror`) | `pose_notes.json` → `triage.keep`, `triage.drop` (number: reason), `triage.mirror` |
| 3-6 | detail, the kept numbers six at a time (`--only ... --cols 3 --cell 500x700 --grid 8 --mirror ...`) | the measures of each image | `pose_notes.json` → `poses` |

- Numbers are fixed by the file's place in `raw/` (sorted by name), on every sheet: image 7 on the
  triage sheet is image 7 on the detail sheet and in the notes. Do not delete or rename files in
  `raw/` between sheets; drop them in `triage` instead.
- Do not read measures off a triage cell; it is for choosing. Do not open a raw image alone unless a
  detail cell is unreadable (it counts toward the budget).
- More than about 24 kept images, or a second phase of the motion: give the sheets to a subagent with
  this file and the list of measures; it fills `poses` and returns only the `pose_ranges.py` table.

## Rulers: measure in body units
Pixels mean nothing across photos of different sizes and distances. Measure against the figure itself:
- **Shoulder width (sw):** shoulder joint to shoulder joint, as it would be seen square-on. In a side or
  three-quarter view the visible width shrinks; estimate it from the head (an adult's shoulder width is
  about two head heights) rather than from the foreshortened shoulders.
- **Body height (h):** sole to top of the head, standing. For a crouched figure, estimate from the head
  (about 7.5 heads for an adult) or from the shin and thigh lengths.
- **Angles:** against the image's horizontal or vertical. A camera tilted more than about 10 degrees
  (the horizon or floor line shows it) makes angles unreliable: mark the pose `"use": false` or note it.

`contact_sheet.py --grid 8` draws eight bands over each image; on a standing adult who fills the frame
one band is roughly one head, which makes heights quick to read.

Reading error to expect: ratios about ±0.1, angles about ±10 degrees. Ranges narrower than the error
say nothing; a single image says nothing about a range.

## The measures
Numbers in `measures` (units are fixed so notes from different people can be merged):

| Key | What it is | Read it as |
|---|---|---|
| `grip_gap_sw` | distance between the two hands along the shaft or handle | shoulder widths |
| `grip_gap_h` | the same, when shoulders cannot be judged | body heights |
| `rear_hand_h` / `front_hand_h` | height of each hand above the ground | body heights (hip is about 0.5, shoulder about 0.8) |
| `front_hand_reach_sw` | how far the front hand is ahead of the chest centre, along the facing | shoulder widths (negative = behind) |
| `shaft_deg` | the long axis of the weapon (shaft, blade, arrow) against horizontal | degrees, tip up positive |
| `torso_turn_deg` | rotation of the shoulder line away from square to the target | degrees (0 = chest faces the target, 90 = side-on) |
| `back_lean_deg` | torso line (hip centre to neck) against vertical | degrees, forward positive |
| `front_knee_deg` / `rear_knee_deg` | bend of each knee | degrees of bend (0 = straight leg) |
| `front_elbow_deg` / `rear_elbow_deg` | bend of each elbow | degrees of bend (0 = straight arm) |
| `stride_h` | distance between the ankles along the ground | body heights |

Words in `measures`, for things better named than measured:

| Key | Values |
|---|---|
| `grip` | `two_hand`, `one_hand`, `braced` (butt grounded or held against the body), `none` |
| `rear_hand_at` | `hip`, `waist`, `chest`, `shoulder`, `head`, `behind` |
| `front_hand_at` | `hip`, `waist`, `chest`, `shoulder`, `head`, `extended` |
| `lead_leg` | `same_side_as_front_hand`, `opposite`, `square` |

On the pose itself: `view` (`side`, `three_quarter`, `front`, `back`, `top`, `other`), `use`
(false keeps the image on record but out of every range) and a free `note`. A measure that cannot be
read on an image is left out or set to null; never guess it to fill the table. A custom key is fine
(`pose_ranges.py` summarises it with a note); define it in the pose card.

## Reading one image
1. Mirror first: build the detail sheet with `--mirror` for the figures the triage marked as facing
   away from the game's facing, so "front" and "rear" mean the same thing on every image.
2. Name the view, and set `use: false` for views that hide the measure you need (a front view hides grip
   spacing; a back view hides the front hand).
3. Find the rulers (head height, shoulder width) before anything else.
4. Read the hands and the weapon first (that is what the pose is for), then the torso, then the legs.
5. Write one sentence in `note` about what makes the pose read: "rear hand at the hip near the butt,
   front arm reaching". The sentences, more than the numbers, catch what a 3D pose gets wrong.

Then run `pose_ranges.py pose_notes.json --view side,three_quarter` and paste its table into the
pose card (`templates/pose-card.md`).

## From ranges to config and checker
- **Key poses** (the idle hold, the end of a thrust, full draw): start from the median; move inside
  the range only for a reason the eye gives (silhouette, readability at the game's size).
- **In-betweens and variants** (several unit types sharing one rig): spread across the range rather than
  copying the median, so a crowd does not move in lockstep.
- **Checker bands:** [min, max] widened by the reading error. A pose that leaves the band is not wrong by
  definition; it is a pose to look at.
- **A range that is too wide** (a grip gap from 0.3 to 2.5) mixes two poses: split the topic (guard and
  thrust, one hand and two hands) and read again.
- Write the numbers into the project's pose data (a JSON of rig targets, a pose library, the checker's
  config), never as constants scattered in code; the pose card says which keys took which values.

## Worked example: two-hand spear grip
The problem: a spearman rig held the shaft with both hands bunched together in front of the chest. At
game size the two fists and two forearms merged into one blob in front of the body and the figure read
as having three arms; nobody could say why it looked wrong.

Twenty references (martial arts stills, spear club photos, two anatomy-style drawings; fourteen usable
from the side or three-quarter) read into these ranges (illustrative):

| Measure | Min | Median | Max |
|---|---|---|---|
| grip_gap_sw | 0.9 | 1.25 | 1.6 |
| rear_hand_h | 0.45 | 0.52 | 0.6 |
| front_hand_reach_sw | 0.6 | 1.1 | 1.8 |
| shaft_deg (guard) | 0 | 12 | 30 |
| torso_turn_deg | 30 | 50 | 75 |
| front_knee_deg | 15 | 35 | 60 |

Counts: `rear_hand_at` hip 11, waist 3; `front_hand_at` extended 12, chest 2.

What the numbers said:
- The rear hand sits at the hip, near the butt end of the shaft; the front hand reaches forward. The
  hands are about one to one and a half shoulder widths apart, not touching.
- The torso turns along the shaft (about half side-on), so the rear shoulder drops back and the arms
  read as two separate lines, one short and bent, one long and reaching.
- Standing at rest is often one-handed with the butt grounded (`grip: braced`): a different topic with
  its own ranges, not a variant of the guard.

The fix went into the rig's grip targets (hand positions along the shaft, the spine twist, the front
knee) and the checker got a band for grip spacing and spine twist. The images stayed in the reference
folder; only the table and the three sentences above went into the repo.

## Common misreadings
- Reading a front view for spacing along a shaft: foreshortening makes every grip look narrow.
- Measuring shoulders in a side view as they appear: they look narrow, so every ratio in shoulder widths
  comes out too big. Use the head as the ruler.
- Mixing phases (a guard and the end of a thrust) in one topic: the range becomes useless.
- Trusting stylised art for a number: drama poses exaggerate reach and twist.
- Copying one striking photo instead of reading a range: the pose then carries one person's habit.
