#!/usr/bin/env python3
"""Check pixel-art PNGs: one pixel grid, no semi-transparent pixels, a colour cap, few orphan pixels.

  python -I pixel_check.py TARGET [TARGET ...] [--json] [--strict] [--config PATH] [--max-colors N]
                           [--scale N|auto] [--frame-width N] [--ignore-box X0,Y0,X1,Y1]...
                           [--match-as PATH] [--background-color RRGGBB]...

Each TARGET is a PNG file or a folder (searched recursively for *.png; folders starting with "." are
skipped); several targets give one merged report (an image named twice is checked once). Images can
be source art drawn at 1:1, art enlarged by a whole number (x2, x3), or captures of the running game.
The script finds the size of one art pixel in the image (the scale) and checks the art at that size.
PNG decoding is stdlib only: any colour type, 1-16 bit, not interlaced.

Configuration: the "pixel_art" object of docs/design/gd.config.json. The script looks for
docs/design/gd.config.json, then gd.config.json, in the target's folder and each folder above it
(or pass --config); with several targets the config is looked up from the first one and applies to
all of them. Every key is optional:
  scale            "auto" (default) or a whole number: the expected size of one art pixel in the image
  max_colors       colour cap for a whole image (default none)
  tile             with max_colors: apply the cap to each tile of this many art pixels instead
                   (a tile sheet whose cells each have a cap)
  frame_width      with max_colors: the image is a horizontal strip of animation frames this many art
                   pixels wide (each frame is the full height); the cap applies to each frame
  frames           the same, given as the number of frames in the strip (frame width = art width / frames)
                   Colour-cap scope: no tile or frame key = the whole image (a whole strip shares one
                   cap); "tile" = each square tile; "frame_width" or "frames" = each frame. Set one of them.
  tolerance        0-255: two pixels whose channels all differ by at most this much count as the same
                   colour when looking for the grid (default 16; colours and orphans are always exact)
  max_bad_cells    percent of grid cells allowed to hold more than one colour (default 2.0; a capture
                   with UI text drawn at screen resolution has about 1-3 %: capture without the UI, or
                   give capture folders a rule with a higher value)
  orphan_permille  orphan pixels per 1000 opaque pixels above which a note is given (default 100; hand-drawn
                   sprites sit around 1-45, dithered ground 60-80, an AI image straight from the model
                   several hundred; set a lower value per family with a rule)
  allow_partial_alpha  true: do not report semi-transparent pixels (default false)
  ignore_boxes     a list of [x0, y0, x1, y1] boxes in image pixels (inclusive) that every check skips:
                   UI text, a HUD or a debug overlay drawn at screen resolution in a capture. Ignored
                   pixels count as transparent for colours and orphans and hold no grid edges.
  background_colors  a list of "#rrggbb" colours the art is shown on (the board ground, the frame fill
                   of a portrait, the comparison sheet). An opaque pixel of one of these colours inside the
                   figure is a background-inside note: on that background it reads as a hole.
  exclude          fnmatch patterns of paths to skip, relative to the game root (* also crosses folders);
                   they apply to files named on the command line too (a file list from version control),
                   not only to folders searched; skipped images are counted ("excluded" in --json, a line
                   in text), and a run where every image is excluded stops with exit 2
  rules            a list of objects {"match": pattern, ...any key above except exclude and rules};
                   the first rule whose pattern matches an image's path (relative to the game root,
                   or to TARGET when there is no config) overrides the keys it sets for that image.
                   Example: {"match": "*units/*", "max_colors": 26}, {"match": "*tiles*", "max_colors": 12,
                   "tile": 32}, {"match": "*captures/*", "scale": 3}
  Keys starting with "_" (in pixel_art and in each rule) are notes for people, such as the reason a cap
  was set ("_why": "approved in round 4, measured 25 + 1"); the script skips them.
Command-line --max-colors, --scale and --frame-width override the config for every image
(--frame-width replaces any tile or frames scope); --ignore-box (repeatable) adds a box to every
image's ignore_boxes; --background-color (repeatable) adds a colour to every image's background_colors.
--match-as PATH: match the rules as if every image sat at PATH (relative to the game root) instead
of where it is; a PATH ending in "/" is a folder and each image keeps its file name. Use it for
variants in a scratch folder, which no family pattern matches: without it they get the defaults.
It needs a config: when none is found above the target (a scratch folder outside the game tree),
pass --config, or the run stops with exit 2 instead of silently using the defaults. When PATH matches
no rule (a typo in the family folder, or a config with no rules), the run stops with exit 2 and lists
the rule patterns, instead of checking against the defaults and reporting 0 problems.
Every image's report names the rule that matched ("rule": its pattern, or null for the defaults).
When the config has rules, images that matched none are counted ("unmatched" in --json, a "hint:"
line in text); this does not change the exit code.

Checks (problem = exit 1; note = exit 1 only with --strict):
  non-uniform-grid  problem  the image is not made of whole, equal pixels:
                             - edges fall on a regular spacing of about r px that is not a whole
                               number, or wobbles (mixed 2- and 3-px pixels from a non-integer
                               resize, or an AI image that never went through a pixel fixer); or
                             - a whole-number grid exists but more than max_bad_cells % of its cells
                               hold several colours (blur, smooth scaling, sub-pixel movement,
                               rotated sprites, text drawn into the art); or
                             - an expected scale was set and the edges do not line up with it.
  partial-alpha     problem  pixels that are neither fully transparent nor fully opaque
  too-many-colors   problem  more distinct colours than the cap (per image, per tile with "tile", per frame
                             with "frame_width" or "frames");
                    note     no cap set, art at 1:1 and more than 256 colours
  frame-size        problem  a strip's art width is not a whole number of frames (frame_width or frames
                             does not fit): frames would drift against their anchor
  not-measured      problem  no opaque pixel is left to check (an empty image, or ignore boxes that cover
                             all of it): every other check would pass on nothing, so the image fails
  orphans           note     orphan pixels (no 8-neighbour of the same colour, not on the outline
                             next to transparency) per 1000 opaque pixels above orphan_permille
  background-inside note     opaque pixels of a background_colors colour that the background around the
                             figure does not reach: a shade step that equals the background reads as a
                             hole. The background is every transparent pixel and every pixel of a
                             background colour joined to the image border through such pixels
                             (4-neighbours), so a background painted behind a portrait counts as
                             background and a matching pixel inside the outline does not. Exact colours.

How the grid is found (heuristics, tuned for few false alarms):
  1. An edge is a place where two neighbouring pixels differ by more than the tolerance. The script
     counts edges per column and per row of the image.
  2. Whole-number scale: for k = 2..32 it finds the share of edges that sit on one column (and one
     row) out of every k. The largest k where at least 90 % of the edges line up is the scale; 1
     when none does. Art at x3 lines up 100 % at k = 3 and about 50 % at k = 2 or 6.
  3. With a scale above 1 it checks each k-by-k cell: one colour (within the tolerance) or not.
  4. With scale 1 it looks for a regular spacing r between 1.5 and 24 px that repeats at least 8 times
     across the edges (a weighted periodogram of the edge counts). If at least 62 % of the edge weight
     follows one spacing, the pixels are blocks that are not whole or not equal: non-uniform-grid.
     Art drawn at 1:1 has edges everywhere and no strong spacing; frame strips and tile layouts repeat
     at larger spacings and are ignored. Images with fewer than 60 edge columns or rows are not judged
     this way (too little evidence).
  5. Still at scale 1: if, on both axes, some positions out of every k (k up to 16) almost never hold
     an edge (under 15 % of their fair share), the pixels have mixed widths, as after a resize by x1.5.
  6. With no colour cap and scale 1, more than 256 colours gives a too-many-colors note.
  Orphans are not reported for images with fewer than 256 opaque art pixels.
What it cannot see: a blotchy downscale that already sits at 1:1 (every pixel is whole, the damage
is in which colour each pixel got), wrong shading, scale, contact with the ground, anything an eye
judges. A clean report is a guard, not an approval; a smoother-looking metric can belong to the
worse image. Palette conformance is not checked here: use shader_audit.py --images (gd-shaders).

Exit codes: 0 = no problems, 1 = problems found (notes too with --strict), 2 = target missing, no
PNG found, bad config or an unreadable PNG.
"""
import argparse
import cmath
import fnmatch
import json
import math
import os
import struct
import sys
import zlib
from pathlib import Path

DEFAULTS = {
    "scale": "auto",
    "max_colors": None,
    "tile": None,
    "frame_width": None,
    "frames": None,
    "tolerance": 16,
    "max_bad_cells": 2.0,
    "orphan_permille": 100,
    "allow_partial_alpha": False,
    "ignore_boxes": [],
    "background_colors": [],
    "exclude": [],
    "rules": [],
}
RULE_KEYS = {"scale", "max_colors", "tile", "frame_width", "frames", "tolerance", "max_bad_cells", "orphan_permille",
             "allow_partial_alpha", "ignore_boxes", "background_colors"}
ALIGN_MIN = 0.90          # share of edges on one residue for a whole-number scale
PERIOD_MIN = 0.62         # edge weight following one spacing (art drawn at 1:1 stays under 0.56)
MIN_EDGE_LINES = 60       # columns/rows with edges needed before judging a spacing
MAX_K = 32
MAX_SPACING = 24.0        # larger regular spacings are frame strips and tile layouts, not pixels
MIN_CYCLES = 8            # a spacing must repeat at least this often across the edges' span
HOLE_SHARE = 0.15         # a position gets less than this share of its fair number of edges: a hole
MIN_ORPHAN_PIXELS = 256   # smaller images are mostly detail; no orphan note
SOFT_COLORS = 256         # more colours than this at 1:1 with no cap: smoothed, not hand-placed


class BadInput(Exception):
    pass


# ---------------------------------------------------------------- PNG (stdlib only; same decoder as shader_audit.py)
def read_png(path: Path):
    """Return (width, height, list of rows of (r, g, b, a)) with 8-bit channels; fully transparent
    pixels become (0, 0, 0, 0)."""
    try:
        data = path.read_bytes()
    except OSError as e:
        raise BadInput(f"{path}: cannot read ({e})")
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise BadInput(f"{path}: not a PNG file")
    pos, idat, plte, trns, hdr = 8, [], None, None, None
    while pos + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if kind == b"IHDR":
            hdr = struct.unpack(">IIBBBBB", body)
        elif kind == b"PLTE":
            plte = [tuple(body[i:i + 3]) for i in range(0, len(body) - 2, 3)]
        elif kind == b"tRNS":
            trns = body
        elif kind == b"IDAT":
            idat.append(body)
        elif kind == b"IEND":
            break
    if not hdr:
        raise BadInput(f"{path}: PNG has no IHDR")
    w, h, depth, ctype, _comp, _filt, interlace = hdr
    if interlace:
        raise BadInput(f"{path}: interlaced PNG is not supported; save it again without interlacing")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(ctype)
    if channels is None or depth not in (1, 2, 4, 8, 16):
        raise BadInput(f"{path}: unsupported PNG color type {ctype} / bit depth {depth}")
    try:
        raw = zlib.decompress(b"".join(idat))
    except zlib.error as e:
        raise BadInput(f"{path}: corrupt PNG data ({e})")
    bpp = max(1, channels * depth // 8)
    stride = (w * channels * depth + 7) // 8
    lines, prev, i = [], bytearray(stride), 0
    for _ in range(h):
        if i + 1 + stride > len(raw):
            raise BadInput(f"{path}: PNG data is truncated")
        ft, line = raw[i], bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if ft == 1:
                line[x] = (line[x] + a) & 255
            elif ft == 2:
                line[x] = (line[x] + b) & 255
            elif ft == 3:
                line[x] = (line[x] + ((a + b) >> 1)) & 255
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                line[x] = (line[x] + (a if pa <= pb and pa <= pc else b if pb <= pc else c)) & 255
            elif ft != 0:
                raise BadInput(f"{path}: bad PNG filter type {ft}")
        lines.append(line)
        prev = line

    def samples(line):
        if depth == 8:
            return list(line)
        if depth == 16:
            return [line[k] for k in range(0, len(line), 2)]
        per, mask, out = 8 // depth, (1 << depth) - 1, []
        for byte in line:
            for k in range(per):
                out.append((byte >> (8 - depth * (k + 1))) & mask)
        return out

    scale = {1: 255, 2: 85, 4: 17, 8: 1, 16: 1}[depth]
    tkey = None
    if trns and ctype in (0, 2) and len(trns) >= (2 if ctype == 0 else 6):
        vals = struct.unpack(">" + "H" * (len(trns) // 2), trns[:2 if ctype == 0 else 6])
        tkey = tuple((v >> 8 if depth == 16 else v * scale) & 255 for v in vals)
    rows = []
    for line in lines:
        s = samples(line)[:w * channels]
        row = []
        for x in range(w):
            px = s[x * channels:(x + 1) * channels]
            if ctype == 3:
                if plte is None or px[0] >= len(plte):
                    raise BadInput(f"{path}: palette index out of range")
                r, g, b = plte[px[0]]
                a = trns[px[0]] if trns and px[0] < len(trns) else 255
            elif ctype in (0, 4):
                r = g = b = px[0] * (scale if ctype == 0 else 1)
                a = px[1] if ctype == 4 else 255
                if tkey and (r,) == tkey:
                    a = 0
            else:
                r, g, b = px[0], px[1], px[2]
                a = px[3] if ctype == 6 else 255
                if tkey and (r, g, b) == tkey:
                    a = 0
            row.append((r, g, b, a) if a else (0, 0, 0, 0))
        rows.append(row)
    return w, h, rows


# ---------------------------------------------------------------- config
def find_config(target: Path, explicit):
    if explicit:
        if not explicit.is_file():
            raise BadInput(f"config not found: {explicit}")
        p = explicit.resolve()
    else:
        p = None
        start = target if target.is_dir() else target.parent
        for d in [start, *start.parents]:
            for c in (d / "docs" / "design" / "gd.config.json", d / "gd.config.json"):
                if c.is_file():
                    p = c
                    break
            if p:
                break
    cfg = dict(DEFAULTS)
    if not p:
        return cfg, None, None
    try:
        data = json.loads(p.read_text(encoding="utf-8-sig"))
    except ValueError as e:
        raise BadInput(f"{p}: invalid JSON ({e})")
    section = data.get("pixel_art", {}) if isinstance(data, dict) else None
    if not isinstance(section, dict):
        raise BadInput(f"{p}: 'pixel_art' must be an object")
    section = without_notes(section)
    check_keys(section, set(DEFAULTS), p, "pixel_art")
    rules = []
    for i, rule in enumerate(section.get("rules", [])):
        if not isinstance(rule, dict) or not isinstance(rule.get("match"), str):
            raise BadInput(f"{p}: pixel_art.rules[{i}] must be an object with a 'match' pattern")
        rule = without_notes(rule)
        check_keys({k: v for k, v in rule.items() if k != "match"}, RULE_KEYS, p, f"pixel_art.rules[{i}]")
        rules.append(rule)
    section["rules"] = rules
    cfg.update(section)
    root = p.parent.parent.parent if p.parent.name == "design" and p.parent.parent.name == "docs" else p.parent
    return cfg, p, root


def without_notes(obj):
    """Keys starting with "_" are notes for people (why a cap was set); readers skip them."""
    return {k: v for k, v in obj.items() if not k.startswith("_")}


def check_keys(section, known, p, where):
    for k, v in section.items():
        if k not in known:
            raise BadInput(f"{p}: unknown key {where}.{k} (known: {', '.join(sorted(known))})")
        ok = {
            "scale": isinstance(v, int) and not isinstance(v, bool) and v >= 1 or v == "auto",
            "max_colors": v is None or isinstance(v, int) and not isinstance(v, bool) and v >= 1,
            "tile": v is None or isinstance(v, int) and not isinstance(v, bool) and v >= 1,
            "frame_width": v is None or isinstance(v, int) and not isinstance(v, bool) and v >= 1,
            "frames": v is None or isinstance(v, int) and not isinstance(v, bool) and v >= 1,
            "tolerance": isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= 255,
            "max_bad_cells": isinstance(v, (int, float)) and not isinstance(v, bool) and 0 <= v <= 100,
            "orphan_permille": isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0,
            "allow_partial_alpha": isinstance(v, bool),
            "ignore_boxes": isinstance(v, list) and all(valid_box(b) for b in v),
            "background_colors": isinstance(v, list) and all(parse_color(c) is not None for c in v),
            "exclude": isinstance(v, list) and all(isinstance(x, str) for x in v),
            "rules": isinstance(v, list),
        }[k]
        if not ok:
            raise BadInput(f"{p}: {where}.{k} has the wrong type or range")


def valid_box(b):
    return (isinstance(b, list) and len(b) == 4 and all(isinstance(v, int) and not isinstance(v, bool) and v >= 0
                                                        for v in b) and b[0] <= b[2] and b[1] <= b[3])


def parse_color(c):
    """'#rrggbb' or 'rrggbb' -> (r, g, b), or None."""
    if not isinstance(c, str):
        return None
    h = c[1:] if c.startswith("#") else c
    if len(h) != 6 or any(ch not in "0123456789abcdefABCDEF" for ch in h):
        return None
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def parse_box(s):
    try:
        box = [int(v) for v in s.split(",")]
    except ValueError:
        box = None
    if not valid_box(box):
        raise BadInput(f"--ignore-box must be X0,Y0,X1,Y1 (whole numbers, inclusive, X0<=X1, Y0<=Y1), got {s!r}")
    return box


def settings_for(cfg, rel, cli, boxes=(), bg=()):
    """The settings for one image and the pattern of the rule that matched (None: the defaults)."""
    s = {k: cfg[k] for k in RULE_KEYS}
    matched = None
    for rule in cfg["rules"]:
        if fnmatch.fnmatch(rel, rule["match"]) or fnmatch.fnmatch(rel.rsplit("/", 1)[-1], rule["match"]):
            s.update({k: v for k, v in rule.items() if k != "match"})
            matched = rule["match"]
            break
    s.update({k: v for k, v in cli.items() if v is not None})
    if cli.get("frame_width") is not None:
        s["tile"] = s["frames"] = None
    s["ignore_boxes"] = list(s["ignore_boxes"]) + list(boxes)
    s["background_colors"] = list(s["background_colors"]) + list(bg)
    return s, matched


# ---------------------------------------------------------------- analysis
def same(p, q, tol):
    if p == q:
        return True
    if not tol or not p[3] or not q[3]:
        return False
    return abs(p[0] - q[0]) <= tol and abs(p[1] - q[1]) <= tol and abs(p[2] - q[2]) <= tol \
        and abs(p[3] - q[3]) <= tol


def edge_profiles(w, h, rows, tol, ign=None):
    """Edge counts per column boundary (hx[x]: between x-1 and x) and per row boundary, plus run lengths.
    ign: rows of 0/1 flags; a pair of pixels with an ignored one holds no edge."""
    hx, hy = [0] * w, [0] * h
    runs1 = runs = 0
    for y in range(h):
        row, last = rows[y], None
        skip = ign[y] if ign else None
        for x in range(1, w):
            if skip and (skip[x - 1] or skip[x]):
                continue
            if not same(row[x - 1], row[x], tol):
                hx[x] += 1
                if last is not None:
                    runs += 1
                    runs1 += (x - last) == 1
                last = x
    lasts = [None] * w
    for y in range(1, h):
        a, b = rows[y - 1], rows[y]
        skip_a, skip_b = (ign[y - 1], ign[y]) if ign else (None, None)
        cnt = 0
        for x in range(w):
            if skip_a and (skip_a[x] or skip_b[x]):
                continue
            if not same(a[x], b[x], tol):
                cnt += 1
                if lasts[x] is not None:
                    runs += 1
                    runs1 += (y - lasts[x]) == 1
                lasts[x] = y
        hy[y] = cnt
    return hx, hy, runs, runs1


def best_residue(hist, k):
    tot = [0] * k
    for i, v in enumerate(hist):
        if v:
            tot[i % k] += v
    o = max(range(k), key=lambda j: tot[j])
    return o, tot[o]


def integer_scale(hx, hy, limit):
    sx, sy = sum(hx), sum(hy)
    if sx + sy == 0:
        return 1, 1.0, 0, 0
    best = (1, 1.0, 0, 0)
    for k in range(2, limit + 1):
        ox, cx = best_residue(hx, k)
        oy, cy = best_residue(hy, k)
        f = (cx + cy) / (sx + sy)
        if f >= ALIGN_MIN:
            best = (k, f, ox, oy)
    return best


def alignment(hx, hy, k):
    sx, sy = sum(hx), sum(hy)
    ox, cx = best_residue(hx, k)
    oy, cy = best_residue(hy, k)
    return ((cx + cy) / (sx + sy) if sx + sy else 1.0), ox, oy


def periodogram(hist, r):
    acc = 0j
    step = cmath.exp(2j * math.pi / r)
    z = 1 + 0j
    for v in hist:
        if v:
            acc += v * z
        z *= step
    return abs(acc)


def spacing(hx, hy):
    """Largest spacing r in [1.5, min(24, span/8)] whose edge weight concentrates on one phase; (r, strength) or None."""
    lines = sum(1 for v in hx if v) + sum(1 for v in hy if v)
    if lines < MIN_EDGE_LINES:
        return None
    tot = sum(hx) + sum(hy)
    if not tot:
        return None

    def trim(hist):
        nz = [i for i, v in enumerate(hist) if v]
        return hist[nz[0]:nz[-1] + 1] if nz else []
    tx, ty = trim(hx), trim(hy)
    span = max(len(tx), len(ty))
    rmax = min(MAX_SPACING, span / MIN_CYCLES)
    if rmax < 1.5:
        return None

    def strength(r):
        return (periodogram(tx, r) + periodogram(ty, r)) / tot
    found, r = [], 1.5
    while r <= rmax:
        found.append((r, strength(r)))
        r += max(0.002, 0.2 * r * r / span)
    peaks = [(r, s) for r, s in found if s >= PERIOD_MIN * 0.85]
    if not peaks:
        return None
    r0 = max(peaks)[0]                             # largest spacing with a strong peak (multiples cancel out)
    best = max(((r0 + d * r0 * r0 / span / 40.0, 0.0) for d in range(-10, 11)), key=lambda t: strength(t[0]))[0]
    return best, strength(best)


def holes(hist, kmax=16):
    """Smallest k (2..kmax) for which some positions out of every k never get an edge: (k, empty) or None.
    Art enlarged by 1.5 has edges at 2 of every 3 columns; art drawn at 1:1 has edges at all of them."""
    nz = [i for i, v in enumerate(hist) if v]
    if not nz:
        return None
    span, tot = nz[-1] - nz[0] + 1, sum(hist)
    for k in range(2, min(kmax, span // MIN_CYCLES) + 1):
        res = [0] * k
        for i, v in enumerate(hist):
            res[i % k] += v
        empty = sum(1 for r in res if r < HOLE_SHARE * tot / k)
        if empty:
            return k, empty
    return None


def bad_cells(w, h, rows, k, ox, oy, tol, ign=None):
    bad = cells = 0
    for cy in range(oy, h - k + 1, k):
        for cx in range(ox, w - k + 1, k):
            if ign and any(any(ign[y][cx:cx + k]) for y in range(cy, cy + k)):
                continue                                         # a cell touching an ignored box
            first = rows[cy][cx]
            opaque = False
            uniform = True
            for y in range(cy, cy + k):
                row = rows[y]
                for x in range(cx, cx + k):
                    p = row[x]
                    opaque = opaque or p[3] > 0
                    if uniform and not same(first, p, tol):
                        uniform = False
            if opaque:
                cells += 1
                bad += not uniform
    return bad, cells


def art_grid(w, h, rows, k, ox, oy):
    return [[rows[y][x] for x in range(ox, w, k)] for y in range(oy, h, k)] if k > 1 else rows


def orphans(art):
    h = len(art)
    w = len(art[0]) if h else 0
    n = opaque = 0
    for y in range(h):
        for x in range(w):
            p = art[y][x]
            if not p[3]:
                continue
            opaque += 1
            if x == 0 or y == 0 or x == w - 1 or y == h - 1:
                continue
            if not (art[y][x - 1][3] and art[y][x + 1][3] and art[y - 1][x][3] and art[y + 1][x][3]):
                continue                                         # outline pixel next to transparency
            if not any(art[y + dy][x + dx] == p for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx):
                n += 1
    return n, opaque


def background_inside(art, colors):
    """Opaque pixels of a background colour that the background reached from the border does not touch:
    (count, first (x, y), box (x0, y0, x1, y1)) in art pixels, or None."""
    h = len(art)
    w = len(art[0]) if h else 0
    if not colors or not w:
        return None

    def open_px(p):
        return not p[3] or p[:3] in colors
    seen = [bytearray(w) for _ in range(h)]
    stack = [(x, y) for x in range(w) for y in (0, h - 1)] + [(x, y) for y in range(h) for x in (0, w - 1)]
    while stack:
        x, y = stack.pop()
        if seen[y][x] or not open_px(art[y][x]):
            continue
        seen[y][x] = 1
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and not seen[ny][nx]:
                stack.append((nx, ny))
    hits = [(x, y) for y in range(h) for x in range(w)
            if not seen[y][x] and art[y][x][3] and art[y][x][:3] in colors]
    if not hits:
        return None
    xs, ys = [x for x, _ in hits], [y for _, y in hits]
    return len(hits), hits[0], (min(xs), min(ys), max(xs), max(ys))


def colors_of(art, x0=0, y0=0, x1=None, y1=None):
    out = set()
    for row in art[y0:y1]:
        for p in row[x0:x1]:
            if p[3]:
                out.add(p[:3])
    return out


def ignore_mask(w, h, boxes):
    """Rows of 0/1 flags for the ignored boxes (clipped to the image) and the number of ignored pixels, or
    (None, 0) when no box falls on the image."""
    boxes = [(b[0], b[1], min(b[2], w - 1), min(b[3], h - 1)) for b in boxes if b[0] < w and b[1] < h]
    if not boxes:
        return None, 0
    ign = [bytearray(w) for _ in range(h)]
    for x0, y0, x1, y1 in boxes:
        for y in range(y0, y1 + 1):
            ign[y][x0:x1 + 1] = b"\x01" * (x1 - x0 + 1)
    return ign, sum(sum(r) for r in ign)


def check_image(path, shown, s, rule=None):
    w, h, rows = read_png(path)
    tol = s["tolerance"]
    res = {"path": shown, "size": [w, h], "rule": rule, "problems": [], "notes": []}
    ign, n_ign = ignore_mask(w, h, s["ignore_boxes"])
    if ign:                                                      # ignored pixels count as transparent
        res["ignored_pixels"] = n_ign
        rows = [[(0, 0, 0, 0) if m else p for p, m in zip(r, mr)] for r, mr in zip(rows, ign)]

    grid_failed = False

    def add(kind, code, msg, fix):
        res["problems" if kind == "problem" else "notes"].append({"code": code, "message": msg, "fix": fix})

    partial = sum(1 for row in rows for p in row if 0 < p[3] < 255)
    res["partial_alpha"] = partial
    if partial and not s["allow_partial_alpha"]:
        add("problem", "partial-alpha", f"{partial} pixels are semi-transparent",
            "pixel art keeps alpha 0 or 255: fade with a dither or by removing pixels; if this is a shadow or "
            "light layer, allow it with a rule (allow_partial_alpha)")

    hx, hy, runs, runs1 = edge_profiles(w, h, rows, tol, ign)
    expected = s["scale"] if s["scale"] != "auto" else None
    limit = max(1, min(MAX_K, w // 2, h // 2))
    k, f, ox, oy = integer_scale(hx, hy, limit)
    grid = {"scale": k, "aligned": round(f, 3), "offset": [ox, oy], "runs": runs,
            "one_pixel_runs": round(runs1 / runs, 3) if runs else None}
    if expected:
        f, ox, oy = alignment(hx, hy, expected) if expected > 1 else (1.0, 0, 0)
        grid.update({"expected": expected, "aligned": round(f, 3), "offset": [ox, oy]})
        if f < ALIGN_MIN:
            grid_failed = True
            add("problem", "non-uniform-grid",
                f"expected pixels of {expected}x{expected} px but only {f:.0%} of the edges line up with that grid "
                f"(found {k if k > 1 else 'no whole-number grid'})",
                "re-export at a whole-number scale with nearest-neighbour filtering, or fix the expected scale")
        k = expected
    if k > 1:
        bad, cells = bad_cells(w, h, rows, k, ox, oy, tol, ign)
        pct = 100.0 * bad / cells if cells else 0.0
        grid.update({"cells": cells, "bad_cells_pct": round(pct, 2)})
        if pct > s["max_bad_cells"] and not grid_failed:
            add("problem", "non-uniform-grid",
                f"{pct:.1f}% of the {k}x{k} cells hold more than one colour ({bad} of {cells}): blur, smooth "
                f"scaling, sub-pixel movement or rotation broke the grid",
                "use nearest filtering and whole-number scaling; snap positions to the art pixel; rotate or "
                "light at art resolution, then scale; capture without UI text if that is the cause")
    elif not expected:
        sp = spacing(hx, hy)
        hole_x, hole_y = holes(hx), holes(hy)
        fix = ("detect the real grid and pack the image to one colour per cell (pixel fixer), then palette-lock; "
               "never resize pixel art by a non-integer factor")
        if sp and sp[1] >= PERIOD_MIN:
            r = sp[0]
            grid.update({"spacing": round(r, 2), "spacing_strength": round(sp[1], 3)})
            why = ("not a whole number: pixels of mixed width" if abs(r - round(r)) > 0.08
                   else "but the edges wobble around it: soft or shifted pixel edges")
            add("problem", "non-uniform-grid",
                f"edges follow a spacing of about {r:.2f} px, {why} (a non-integer resize, or an AI image that "
                f"was not put through a pixel fixer)", fix)
        elif hole_x and hole_y:
            kk, empty = min(hole_x, hole_y)
            grid.update({"holes": [kk, empty]})
            add("problem", "non-uniform-grid",
                f"{empty} of every {kk} columns/rows never hold an edge: pixels of mixed width, as from a resize by "
                f"about x{kk / (kk - empty):.2f}", fix)
    res["grid"] = grid
    art = art_grid(w, h, rows, k, ox, oy) if k > 1 else rows
    res["art_size"] = [len(art[0]) if art else 0, len(art)]

    cols = colors_of(art)
    res["colors"] = len(cols)
    cap, tile = s["max_colors"], s["tile"]
    fw, nf = s["frame_width"], s["frames"]
    if sum(v is not None for v in (tile, fw, nf)) > 1:
        raise BadInput(f"{shown}: tile, frame_width and frames each set a colour-cap scope; set only one")
    aw, ah = res["art_size"]
    if nf is not None and aw % nf:
        add("problem", "frame-size", f"art width {aw} is not a whole number of {nf} frames",
            "check the frame count, or export the strip with every frame the same width")
    elif nf is not None:
        fw = aw // nf
    elif fw is not None and aw % fw:
        add("problem", "frame-size",
            f"art width {aw} is not a whole number of frames {fw} px wide ({aw / fw:.2f} frames)",
            "check the frame width, or export the strip with every frame the same width")
    frame_bad = (nf is not None or fw is not None) and (not fw or aw % fw != 0)
    if fw and not frame_bad:
        counts = [len(colors_of(art, fx, 0, fx + fw, ah)) for fx in range(0, aw, fw)]
        over = [(n, i) for i, n in enumerate(counts) if cap and n > cap]
        res.update({"frames": len(counts), "frames_over_cap": len(over), "max_frame_colors": max(counts)})
    if frame_bad:
        pass                                                     # frame-size already reported; no cap to apply
    elif cap and fw:
        if over:
            worst = max(over)
            add("problem", "too-many-colors",
                f"{len(over)} of {len(counts)} frames have more than {cap} colours (worst: frame {worst[1] + 1} "
                f"with {worst[0]}; the whole strip has {len(cols)})",
                "merge near shades into the effect's ramp rather than raising the cap")
    elif cap and tile:
        over = []
        for ty in range(0, ah, tile):
            for tx in range(0, aw, tile):
                n = len(colors_of(art, tx, ty, tx + tile, ty + tile))
                if n > cap:
                    over.append((n, tx // tile, ty // tile))
        res["tiles_over_cap"] = len(over)
        if over:
            worst = max(over)
            add("problem", "too-many-colors",
                f"{len(over)} tiles of {tile}x{tile} have more than {cap} colours (worst: tile {worst[1]},{worst[2]} "
                f"with {worst[0]})",
                "merge near shades into the material's ramp, or record a named exception in the art rules")
    elif cap and len(cols) > cap:
        add("problem", "too-many-colors", f"{len(cols)} colours, cap {cap}",
            "remove shades (merge near colours into the ramp) rather than raising the cap")
    elif not cap and k == 1 and len(cols) > SOFT_COLORS:
        add("note", "too-many-colors",
            f"{len(cols)} colours with no cap set: hand-placed pixel art rarely passes {SOFT_COLORS}; smooth scaling, "
            f"blur, JPEG, or an AI image or 3D render that was never reduced adds in-between colours",
            "reduce to the game's palette (and run the pixel fixer for AI images); set max_colors for this family")

    n, opaque = orphans(art)
    if not opaque:
        add("problem", "not-measured",
            "no opaque pixel to check" + (" outside the ignore boxes" if ign else "") +
            ": 0 problems here would mean nothing was measured",
            "check the right file (an empty export?), or shrink the ignore boxes so the art is inside the check")
    pm = 1000.0 * n / opaque if opaque else 0.0
    res["orphans"] = n
    res["orphan_permille"] = round(pm, 1)
    if pm > s["orphan_permille"] and opaque >= MIN_ORPHAN_PIXELS:
        add("note", "orphans", f"{n} orphan pixels, {pm:.1f} per 1000 opaque pixels (note above {s['orphan_permille']})",
            "check at x4-x6 zoom: keep intended single pixels (eyes, highlights, sparks); merge stray ones into a "
            "neighbour's colour")

    found = background_inside(art, {parse_color(c) for c in s["background_colors"]})
    res["background_inside"] = found[0] if found else 0
    if found:
        n_bg, (fx, fy), (x0, y0, x1, y1) = found
        kk, gx, gy = (k, ox, oy) if k > 1 else (1, 0, 0)

        def at(x, y):
            return f"{gx + x * kk},{gy + y * kk}"
        colour = "#%02x%02x%02x" % art[fy][fx][:3]
        res["background_inside_box"] = [gx + x0 * kk, gy + y0 * kk, gx + x1 * kk + kk - 1, gy + y1 * kk + kk - 1]
        add("note", "background-inside",
            f"{n_bg} opaque art pixels inside the figure have a background colour ({colour}, first at {at(fx, fy)}, "
            f"box {at(x0, y0)} to {at(x1, y1)} in image pixels): on that background they read as holes",
            "give that shade its own colour, at least one step away from the background; keep it only where the "
            "background is meant to show through (a gap between arm and body), checked at x4-x6")
    return res


# ---------------------------------------------------------------- main
def collect(target: Path, base: Path, exclude):
    """(files to check, files skipped by exclude) for one target."""
    if target.is_file():
        if any(fnmatch.fnmatch(rel_path(target, base), pat) for pat in exclude):
            return [], [target]
        return [target], []
    files, skipped = [], []
    for p in sorted(target.rglob("*")):
        if p.suffix.lower() != ".png" or not p.is_file():
            continue
        rel = p.relative_to(target).parts
        if any(part.startswith(".") for part in rel[:-1]):
            continue
        if any(fnmatch.fnmatch(rel_path(p, base), pat) for pat in exclude):
            skipped.append(p)
            continue
        files.append(p)
    return files, skipped


def rel_path(p: Path, base: Path):
    try:
        return p.resolve().relative_to(base.resolve()).as_posix()
    except ValueError:
        return p.as_posix()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", type=Path, nargs="+", help="PNG files or folders of PNGs")
    ap.add_argument("--config", type=Path)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="notes fail too")
    ap.add_argument("--max-colors", type=int, metavar="N", help="colour cap for every image")
    ap.add_argument("--scale", metavar="N|auto", help="expected size of one art pixel in the image")
    ap.add_argument("--frame-width", type=int, metavar="N",
                    help="images are strips of frames N art pixels wide: the colour cap applies per frame")
    ap.add_argument("--ignore-box", action="append", metavar="X0,Y0,X1,Y1",
                    help="skip this box of image pixels (inclusive), e.g. UI text in a capture (repeatable)")
    ap.add_argument("--background-color", action="append", metavar="RRGGBB",
                    help="a colour the art is shown on; opaque pixels of it inside the figure are noted (repeatable)")
    ap.add_argument("--match-as", metavar="PATH",
                    help="match the config rules as if the images sat at PATH (a folder when it ends in /)")
    a = ap.parse_args()
    try:
        targets = []
        for t in a.target:
            target = t.resolve()
            if not target.exists():
                raise BadInput(f"target not found: {t}")
            if target.is_file() and target.suffix.lower() != ".png":
                raise BadInput(f"target is not a PNG file or a folder: {t}")
            targets.append((t, target))
        first = targets[0][1]
        cfg, cfg_path, root = find_config(first, a.config)
        cli = {"max_colors": a.max_colors, "frame_width": a.frame_width}
        boxes = [parse_box(b) for b in a.ignore_box or []]
        bg = a.background_color or []
        for c in bg:
            if parse_color(c) is None:
                raise BadInput(f"--background-color must be RRGGBB or #RRGGBB, got {c!r}")
        match_as = a.match_as.replace("\\", "/") if a.match_as else None
        if match_as and not cfg_path:
            raise BadInput(f"--match-as needs the game's config, and no docs/design/gd.config.json or "
                           f"gd.config.json was found in {targets[0][0]} or the folders above it (a scratch folder "
                           f"outside the game tree?): pass --config PATH")
        if a.max_colors is not None and a.max_colors < 1:
            raise BadInput("--max-colors must be at least 1")
        if a.frame_width is not None and a.frame_width < 1:
            raise BadInput("--frame-width must be at least 1")
        if a.scale is not None:
            if a.scale == "auto":
                cli["scale"] = "auto"
            elif a.scale.isdigit() and int(a.scale) >= 1:
                cli["scale"] = int(a.scale)
            else:
                raise BadInput("--scale must be a whole number or 'auto'")
        if root:
            base = root
        elif len(targets) == 1:
            base = first if first.is_dir() else first.parent
        else:
            try:
                base = Path(os.path.commonpath([str(t if t.is_dir() else t.parent) for _, t in targets]))
            except ValueError:                                     # different drives: no common folder
                base = first if first.is_dir() else first.parent
        files, excluded = {}, {}
        for t, target in targets:
            found, skipped = collect(target, base, cfg["exclude"])
            if not found and target.is_dir():
                raise BadInput(f"no PNG files under {t}")
            for f in found:
                files.setdefault(f.resolve(), f)
            for f in skipped:
                excluded.setdefault(f.resolve(), f)
        if not files:
            raise BadInput(f"every image given matches an exclude pattern of the config "
                           f"({', '.join(cfg['exclude'])}): nothing to check")
        results = []
        for f in files.values():
            rel = rel_path(f, base)
            as_rel = rel
            if match_as:
                as_rel = match_as + f.name if match_as.endswith("/") else match_as
            s, rule = settings_for(cfg, as_rel, cli, boxes, bg)
            if match_as and rule is None:
                pats = ", ".join(r["match"] for r in cfg["rules"]) or "none"
                raise BadInput(f"--match-as {a.match_as} matches no rule in {cfg_path} (as {as_rel}; rule patterns: "
                               f"{pats}): the check would use the defaults and say nothing about the family's "
                               f"caps; fix the path, or add a rule for that family")
            results.append(check_image(f, rel, s, rule))
    except BadInput as e:
        if a.json:
            print(json.dumps({"tool": "pixel_check", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}")
        sys.exit(2)

    n_prob = sum(len(r["problems"]) for r in results)
    n_note = sum(len(r["notes"]) for r in results)
    failed = bool(n_prob) or (a.strict and bool(n_note))
    unmatched = sum(1 for r in results if r["rule"] is None) if cfg["rules"] else 0
    if a.json:
        print(json.dumps({"tool": "pixel_check", "config": str(cfg_path) if cfg_path else None,
                          "images": results, "problems": n_prob, "notes": n_note, "unmatched": unmatched,
                          "excluded": len(excluded),
                          "ok": not failed}, ensure_ascii=False, indent=2))
    else:
        print(f"pixel_check · {len(results)} images" + (f" · config {cfg_path}" if cfg_path else " · no config"))
        for r in results:
            g = r["grid"]
            scale = f"x{g.get('expected', g['scale'])}" if g["scale"] > 1 or g.get("expected") else "1:1"
            per_frame = f" ({r['frames']} frames, at most {r['max_frame_colors']} each)" if "frames" in r else ""
            head = (f"{r['path']} {r['size'][0]}x{r['size'][1]} · pixels {scale} · {r['colors']} colours{per_frame} · "
                    f"orphans {r['orphan_permille']}‰")
            if cfg["rules"]:
                head += f" · rule {r['rule']}" if r["rule"] else " · rule none (defaults)"
            if r.get("ignored_pixels"):
                head += f" · {r['ignored_pixels']} px ignored"
            items = [("PROBLEM", i) for i in r["problems"]] + [("note", i) for i in r["notes"]]
            if not items:
                print(f"ok      {head}")
                continue
            print(f"        {head}")
            for kind, it in items:
                print(f"{kind:7} {r['path']} [{it['code']}] {it['message']}\n        fix: {it['fix']}")
        if excluded:
            print(f"excluded by the config: {len(excluded)} images (exclude {', '.join(cfg['exclude'])})")
        if unmatched:
            print(f"hint: {unmatched} of {len(results)} images matched no rule and use the defaults; for variants "
                  f"in a scratch folder pass --match-as <family folder>/, for a family with no rule add one")
        print(f"{n_prob} problems · {n_note} notes")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
