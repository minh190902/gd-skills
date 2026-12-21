# Pose card: <topic>

One card per motion or grip. It records what the references showed in numbers, where the numbers went,
and the lessons the eye found. Keep it in the game's design or art docs; keep the images out of git.

- **Reference folder (outside git):** `<path>/<topic>/` with `queue.json` (Q queries) and `raw/sources.json`
  (N images fetched YYYY-MM-DD, with the user's go-ahead per run)
- **Notes:** `pose_notes.json` (triage: K kept of N; measures read from D detail sheets; views used: side,
  three_quarter; image reads this session: R of 6, subagent: yes/no)
- **Game view and facing:** <camera angle, facing before flip>

## Ranges (from `pose_ranges.py`)
| Measure | Min | Median | Max | Used for |
|---|---|---|---|---|
| grip_gap_sw | | | | rig grip offsets |
| shaft_deg | | | | idle and thrust key poses |
| torso_turn_deg | | | | spine twist |

## Poured into
- Pose config: `<file>` keys `<...>` set to the median (key poses) or a value inside the range (in-betweens).
- Checker: `<file or rule>` band = [min, max] widened by the reading error (about ±0.1 of a ratio, ±10°).

## Lessons (what the eye found)
- What read wrong before, and why the numbers fix it.

## Still open
- Measures read on fewer than 3 images; motions with no usable side view.
