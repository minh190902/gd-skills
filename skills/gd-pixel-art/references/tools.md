# pixel_check.py and compare_sheet.py — commands, flags, configuration

Loaded from gd-pixel-art when a command needs a flag beyond the three in SKILL.md, or when setting up the `pixel_art` config. `<skill_dir>` is the gd-pixel-art directory. The scripts' docstrings are the full reference.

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
- `pixel_check.py` takes one or more files or folders (one merged report). Problems (exit 1): `non-uniform-grid` (mixed pixel sizes from a non-integer resize, an AI image never put through a pixel fixer, blur or sub-pixel movement in a capture, or a grid that does not match `--scale`), `partial-alpha` (semi-transparent pixels), `too-many-colors` (over the cap), `frame-size` (a strip that is not a whole number of frames), `not-measured` (no opaque pixel left to check: an empty export, or ignore boxes over all of it; 0 problems there would mean nothing was measured). Notes (exit 1 only with `--strict`): `orphans` (single pixels with no same-colour neighbour, per thousand), `background-inside` (opaque pixels of a `background_colors` colour that the background around the figure does not reach: a shade equal to the background reads as a hole; `--background-color RRGGBB` adds one for a run), `too-many-colors` with no cap set (over 256 colours at 1:1 usually means smoothing or an unreduced AI image or render). With `--strict`, notes alone give exit 1: read the summary line (`0 problems · 2 notes`) together with the exit code, never one of them.
- Configuration: the `pixel_art` object (`scale`, `max_colors`, `tile`, `frame_width`, `frames`, `tolerance`, `max_bad_cells`, `orphan_permille`, `allow_partial_alpha`, `ignore_boxes`, `background_colors`, `exclude` (also applied to files named on the command line, such as a `git ls-files` list; skipped images are counted), and `rules` per path pattern so each family gets its own cap). Rules match by path, so a variant in a scratch folder silently gets the defaults: check it with `--match-as <family folder>/`; every report names the rule that matched. When the config has rules, images that matched none are counted (a `hint:` line, `"unmatched"` in `--json`); `--match-as` with no config found stops with exit 2 and asks for `--config`, and a `--match-as` path that matches no rule (a typo in the family folder) stops with exit 2 and lists the rule patterns. `--ignore-box` (or `ignore_boxes`) skips UI text, HUD and debug overlays in captures. **Cap scope:** with no `tile` or frame key a cap covers the whole image, so a strip's frames share one cap; `tile` caps each square tile; `frame_width` or `frames` caps each frame of a horizontal strip. The art rules say which scope each family's cap means. Keys starting with `_` (in `pixel_art` and in each rule) are notes for people, such as why a cap was set, and are skipped. The docstring lists every key and how the grid is found.
- What it cannot see: a blotchy downscale that already sits at 1:1, wrong shading, wrong scale, floating objects, anything in motion. Palette conformance is not checked here: use `shader_audit.py --images` from `gd-shaders`.
- `compare_sheet.py` writes one PNG. Default: options as columns, whole-number zooms as rows (nearest neighbour), a big letter under each column. `--cols N`: a grid, one asset per row, N states per row (images given row by row, approved state first). `--strip W`: a motion contact sheet, one strip per row cut into frames W art pixels wide (frame edges, colour and anchor drift; not timing). Labels (`--labels`, `--row-labels`) are 1-4 characters of A-Z, 0-9 and `-` (a bitmap font); `--caption LABEL=TEXT` puts a line in any language under a column (TrueType font: `--font`, or a common system font); `--row-caption LABEL=TEXT` does the same under a row label (with `--cols` or `--strip`). `--crop X0,Y0,X1,Y1` cuts every compared image first, so diff shares and near-twin checks measure the object, not a large capture around it. `--json` gives each column's x and row's y range on the sheet. `--ref IMG[:LABEL]` adds a reference column (an approved sibling) that is never diffed, checked or counted; `--append IMG[:LABEL]` adds a row at x1 under the sheet (engine capture crops), shown only. Exit 1 when two options, or two states in a row, differ in under 1 % of their pixels; the message names the changed pixels and their box, so options that differ only in one small feature (a brow, a mouth stroke) are measured again with `--crop` to that box. A note over 4 options (the baseline and references do not count). `--diff`: against the first image (of each row) a magenta mask row, and each image's changed share, bounding box and the changed share inside that box (`box_pct`), in text and `--json`. `--keep-rows N`: every image keeps the baseline's size, foot line and the N-1 rows above it, or `bottom-rows-changed`.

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
Once a family is approved, set its `orphan_permille` to the measured value + 1 so regressions show. Measure the whole approved batch and take its highest value, not one asset's: one batch of 64x64 faces ran 5-7 per thousand against a ceiling of 5. Small images carry few opaque pixels, so each 1-px feature (an eye highlight, a stud) weighs more per thousand: give each size its own rule (a folder per size, or a pattern on the file name) instead of one ceiling for every size. Images under 256 opaque pixels get no orphan note at all.

