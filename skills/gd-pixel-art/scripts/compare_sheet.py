#!/usr/bin/env python3
"""Put art variants side by side at whole-number zooms, with a big letter under each, for the owner to pick.

  python -I compare_sheet.py OUT.png IMG [IMG ...] [--zoom 1,2,3] [--bg HEX] [--labels A,B,C]
                             [--min-diff PCT] [--diff] [--keep-rows N] [--ref IMG[:LABEL]]...
                             [--append IMG[:LABEL]]... [--caption LABEL=TEXT]... [--font FILE.ttf]
                             [--crop X0,Y0,X1,Y1] [--json] [--strict]
  python -I compare_sheet.py OUT.png IMG [IMG ...] --cols N [--row-labels R1,R2] [--row-caption R1=TEXT]...
                             [--zoom Z] [...]
  python -I compare_sheet.py OUT.png STRIP [STRIP ...] --strip FRAME_W [--row-labels R1,R2]
                             [--row-caption R1=TEXT]... [--zoom Z] [...]

OUT.png is the sheet to write (its folder must exist; keep review sheets in a git-ignored scratch
folder). Three layouts:

Options (default). Each IMG is one option, one column: put the current version first when there is one,
so the owner compares against what ships now. Each zoom is one row, nearest-neighbour only (one art
pixel becomes z x z screen pixels, never smoothed).

Grid (--cols N): assets x states. The images are given row by row, N per row: each row is one asset,
each column one state (put the approved state first in every row). Drawn at one zoom (--zoom with one
value, default 3). Columns are labelled A, B, C ... (or --labels, N entries), rows 1, 2, 3 ... (or
--row-labels). The image count must be a multiple of N.

Strip (--strip FRAME_W): motion review. Each image is a horizontal strip of animation frames FRAME_W
art pixels wide; each strip becomes one row with its frames as columns, numbered 1, 2, 3 ... (or
--labels), rows A, B, C ... (or --row-labels). One zoom, default 3. A strip whose width is not a
whole number of frames is an error (exit 2). A contact sheet shows frame edges, colour and anchor
drift; it does not show timing: judge motion in the engine.

--ref IMG[:LABEL] (repeatable): a reference shown beside the options, for example an approved sibling
the new asset must match. It is an extra column at the right (every zoom row in the options layout, the
first row in grid and strip layouts), labelled R1, R2 ... or LABEL. A reference is never diffed, never
row-checked, never part of a near-twin check and never counted as an option.

--append IMG[:LABEL] (repeatable): one more row under the column labels holding IMG at x1, left-aligned,
labelled C1, C2 ... or LABEL; for in-engine capture crops, so one sheet carries options, diff and
captures. Appended images are shown only, never checked.

--caption LABEL=TEXT (repeatable): a caption in any language, drawn under that column's letter (a column
of the sheet or a --ref label), wrapped to the column; a column widens up to about 260 px to fit it.
Captions are drawn with a TrueType font: --font FILE (a .ttf or .ttc with TrueType outlines; CFF-based
.otf is not read). Without --font the script tries a few common system fonts and says so when none is
found. A character the font has no glyph for is an error (exit 2): pick a font that covers the language.

--row-caption LABEL=TEXT (repeatable, with --cols or --strip): the same for a row: a caption in any
language drawn under that row's label at the left edge (LABEL is a --row-labels entry or a default
row label), wrapped to the label column, which widens up to about 200 px to fit it. Same font rules.

--crop X0,Y0,X1,Y1: cut every compared image (not --ref or --append) to this box of its pixels
(inclusive) before anything else, so --diff shares, near-twin checks and --keep-rows are measured on
the object, not diluted by a large capture around it. Not with --strip.

In every layout images sit on the row's bottom line (feet on one ground line) and are centred in their
column. Labels are 1-4 characters from A-Z, 0-9 and "-" (lower case is raised): the font is a built-in
bitmap. Anything longer, or in the owner's language, goes in a --caption (columns) or a --row-caption
(rows of a grid or strip).
--json gives the sheet's layout: each column's x range and each row's y range in sheet pixels, so a
reviewer can crop one cell.
Transparent and semi-transparent pixels are blended over the background colour (--bg, default 808080,
a neutral grey that shows dark outlines and light highlights alike; try the game's ground colour too).
The left edge of each row shows its zoom ("x2") or row label. PNG reading and writing is stdlib only.

--diff: compare against a baseline: the first image (options) or the first cell of each row (grid,
strip). A row labelled DIFF, drawn at the largest zoom (after each row in grid and strip layouts),
shows each other image as a darkened copy with every pixel that differs from the baseline in bright
magenta (the baseline shows darkened). The output, text and --json alike, gives each image's changed
pixels, their share, the bounding box of the changes in art pixels (x0, y0, x1, y1, inclusive;
"bbox": null when nothing changed) and the changed share inside that box ("box_pct"): a small feature
change (a brow, a mouth) is a tiny share of the image but a large share of its box. Use it before reviewing two versions of one asset: review what
changed, not what both share. Only images of the baseline's size are compared.

--keep-rows N: for derived states of an approved asset (damaged, burning, open, lit). Against the same
baseline as --diff, every other image must be the same size and keep, pixel for pixel, the baseline's
foot line (its lowest row with an opaque pixel), the N-1 rows above it and every row below it. A state
that moves the foot line or the outline at the base breaks the anchor and the ground contact.

There is no configuration: the sheet is a one-off for a review message.

Checks (problem = exit 1; note = exit 1 only with --strict):
  near-identical      problem  two options (or two states in one grid row) of the same size differ in
                               fewer than PCT % of their pixels (--min-diff, default 1.0): the owner
                               cannot see a real choice; drop one or make the difference real (not
                               checked for strips: held frames repeat on purpose). The message gives the
                               changed pixels, their box and the share of the box: options that differ
                               only in a small feature are measured with --crop to that feature
  bottom-rows-changed problem  with --keep-rows, an image changes the baseline's bottom rows or size
  too-many-options    note     more than 4 options: an owner compares at most 4 well; split the sheet
                               (the --diff or --keep-rows baseline and --ref images do not count)
  diff-size-mismatch  note     with --diff, an image is not the baseline's size: no diff for it (crop or
                               export both versions at the same size to compare them)
The sheet is written even when a check fails.

Exit codes: 0 = sheet written, no problems; 1 = sheet written, problems found (notes too with
--strict); 2 = an input is missing or not a readable PNG, bad arguments, or the sheet would be larger
than 8192 px on a side (use fewer zooms or fewer options).
"""
import argparse
import importlib.util
import json
import math
import os
import struct
import sys
import unicodedata
import zlib
from pathlib import Path

MAX_SIDE = 8192
MAX_OPTIONS = 4
MARGIN = 16
GAP = 24
LETTER_SCALE = 8          # 5x7 glyph -> 40x56 px letters
ZOOM_SCALE = 3            # row labels "x2"
CAPTION_PX = 20           # caption font size (em) in sheet pixels
CAPTION_MAX_W = 260       # a column widens up to this to fit a caption, then the caption wraps
ROW_CAPTION_MAX_W = 200   # the row label column widens up to this to fit a row caption, then it wraps
ROW_CAPTION_GAP = 4       # between a row label and its caption
SUPERSAMPLE = 4           # caption rasterizer: 4x4 samples per pixel
FONT_GUESSES = ["{windir}/Fonts/arial.ttf", "{windir}/Fonts/segoeui.ttf", "{windir}/Fonts/tahoma.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf", "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf",
                "/System/Library/Fonts/Supplemental/Arial.ttf", "/Library/Fonts/Arial.ttf"]

# 5x7 bitmap font: each glyph is 7 rows of 5 bits.
FONT = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "C": ["01110", "10001", "10000", "10000", "10000", "10001", "01110"],
    "D": ["11110", "10001", "10001", "10001", "10001", "10001", "11110"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "F": ["11111", "10000", "10000", "11110", "10000", "10000", "10000"],
    "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01111"],
    "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
    "I": ["01110", "00100", "00100", "00100", "00100", "00100", "01110"],
    "J": ["00111", "00010", "00010", "00010", "00010", "10010", "01100"],
    "K": ["10001", "10010", "10100", "11000", "10100", "10010", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "N": ["10001", "10001", "11001", "10101", "10011", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "Q": ["01110", "10001", "10001", "10001", "10101", "10010", "01101"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "V": ["10001", "10001", "10001", "10001", "10001", "01010", "00100"],
    "W": ["10001", "10001", "10001", "10101", "10101", "10101", "01010"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "Y": ["10001", "10001", "01010", "00100", "00100", "00100", "00100"],
    "Z": ["11111", "00001", "00010", "00100", "01000", "10000", "11111"],
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
    "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
    "3": ["11111", "00010", "00100", "00010", "00001", "10001", "01110"],
    "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
    "5": ["11111", "10000", "11110", "00001", "00001", "10001", "01110"],
    "6": ["00110", "01000", "10000", "11110", "10001", "10001", "01110"],
    "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
    "9": ["01110", "10001", "10001", "01111", "00001", "00010", "01100"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "x": ["00000", "00000", "10001", "01010", "00100", "01010", "10001"],
}


def load_reader():
    """read_png and BadInput from pixel_check.py next to this file (python -I puts no folder on sys.path)."""
    spec = importlib.util.spec_from_file_location("pixel_check", Path(__file__).with_name("pixel_check.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.read_png, mod.BadInput


read_png, BadInput = load_reader()


class Font:
    """A TrueType font read with the standard library: cmap formats 4 and 12, simple and composite glyphs
    (accented letters are often composites), advance widths. No hinting, no kerning, no shaping: enough for
    Latin, Vietnamese, Cyrillic or Greek captions, not for scripts that need shaping."""

    def __init__(self, path: Path):
        try:
            self.d = path.read_bytes()
        except OSError as e:
            raise BadInput(f"font {path}: cannot read ({e})")
        try:
            self._parse(path)
        except (struct.error, IndexError, KeyError, ValueError) as e:
            raise BadInput(f"font {path}: not a readable TrueType font ({e})")

    def u16(self, o):
        return struct.unpack_from(">H", self.d, o)[0]

    def s16(self, o):
        return struct.unpack_from(">h", self.d, o)[0]

    def u32(self, o):
        return struct.unpack_from(">I", self.d, o)[0]

    def f2(self, o):
        return self.s16(o) / 16384.0

    def _parse(self, path):
        off, tag = 0, self.d[:4]
        if tag == b"ttcf":                                    # a collection: the first font
            off = self.u32(12)
            tag = self.d[off:off + 4]
        if tag == b"OTTO":
            raise BadInput(f"font {path}: CFF outlines (.otf) are not supported; pass a TrueType .ttf font")
        if tag not in (b"\x00\x01\x00\x00", b"true"):
            raise BadInput(f"font {path}: not a TrueType font")
        self.t = {}
        for i in range(self.u16(off + 4)):
            rec = off + 12 + 16 * i
            self.t[self.d[rec:rec + 4].decode("latin-1")] = self.u32(rec + 8)
        missing = [k for k in ("head", "hhea", "hmtx", "loca", "glyf", "cmap", "maxp") if k not in self.t]
        if missing:
            raise BadInput(f"font {path}: no {', '.join(missing)} table (only TrueType outline fonts are read)")
        head, hhea = self.t["head"], self.t["hhea"]
        self.upem = self.u16(head + 18) or 1000
        self.long_loca = self.s16(head + 50) == 1
        self.ascent, self.descent = self.s16(hhea + 4), self.s16(hhea + 6)
        self.n_hm = max(1, self.u16(hhea + 34))
        self.n_glyphs = self.u16(self.t["maxp"] + 4)
        base, best = self.t["cmap"], None
        for i in range(self.u16(base + 2)):
            pid, eid, sub = self.u16(base + 4 + 8 * i), self.u16(base + 6 + 8 * i), self.u32(base + 8 + 8 * i)
            fmt = self.u16(base + sub)
            if fmt in (4, 12) and pid in (0, 3) and not (pid == 3 and eid == 0):
                if best is None or fmt == 12 and best[0] == 4:
                    best = (fmt, base + sub)
        if best is None:
            raise BadInput(f"font {path}: no Unicode character map (cmap format 4 or 12)")
        self.cmap_fmt, self.cmap = best

    def glyph(self, ch):
        """Glyph index of a character, 0 when the font has none."""
        c, o = ord(ch), self.cmap
        if self.cmap_fmt == 12:
            for i in range(self.u32(o + 12)):
                g = o + 16 + 12 * i
                if self.u32(g) <= c <= self.u32(g + 4):
                    return self.u32(g + 8) + c - self.u32(g)
            return 0
        if c > 0xFFFF:
            return 0
        n = self.u16(o + 6) // 2
        ends, starts = o + 14, o + 16 + 2 * n
        deltas, ranges = starts + 2 * n, starts + 4 * n
        for i in range(n):
            if self.u16(ends + 2 * i) >= c:
                if self.u16(starts + 2 * i) > c:
                    return 0
                ro = self.u16(ranges + 2 * i)
                if not ro:
                    return (c + self.u16(deltas + 2 * i)) & 0xFFFF
                g = self.u16(ranges + 2 * i + ro + 2 * (c - self.u16(starts + 2 * i)))
                return (g + self.u16(deltas + 2 * i)) & 0xFFFF if g else 0
        return 0

    def advance(self, g):
        return self.u16(self.t["hmtx"] + 4 * min(g, self.n_hm - 1))

    def loca(self, g):
        o = self.t["loca"]
        return self.u32(o + 4 * g) if self.long_loca else 2 * self.u16(o + 2 * g)

    def contours(self, g, depth=0):
        """Outline of glyph g: a list of contours, each a list of (x, y, on_curve) in font units."""
        if g >= self.n_glyphs or depth > 8:
            return []
        start, end = self.loca(g), self.loca(g + 1)
        if end <= start:
            return []
        p, d = self.t["glyf"] + start, self.d
        nc = self.s16(p)
        if nc < 0:                                            # composite: other glyphs moved and scaled
            out, q = [], p + 10
            while True:
                fl, gi = self.u16(q), self.u16(q + 2)
                q += 4
                if fl & 1:
                    dx, dy = self.s16(q), self.s16(q + 2)
                    q += 4
                else:
                    dx, dy = struct.unpack_from(">bb", d, q)
                    q += 2
                if not fl & 2:                                # anchored by point numbers: not supported
                    dx = dy = 0
                a, b, c, e = 1.0, 0.0, 0.0, 1.0
                if fl & 0x8:
                    a = e = self.f2(q)
                    q += 2
                elif fl & 0x40:
                    a, e = self.f2(q), self.f2(q + 2)
                    q += 4
                elif fl & 0x80:
                    a, b, c, e = self.f2(q), self.f2(q + 2), self.f2(q + 4), self.f2(q + 6)
                    q += 8
                for cont in self.contours(gi, depth + 1):
                    out.append([(a * x + c * y + dx, b * x + e * y + dy, on) for x, y, on in cont])
                if not fl & 0x20:
                    return out
        ends = [self.u16(p + 10 + 2 * i) for i in range(nc)]
        if not ends:
            return []
        q = p + 10 + 2 * nc
        q += 2 + self.u16(q)                                   # skip the instructions
        npts, flags = ends[-1] + 1, []
        while len(flags) < npts:
            f = d[q]
            q += 1
            flags.append(f)
            if f & 8:
                flags.extend([f] * d[q])
                q += 1
        flags = flags[:npts]
        coords = []
        for short, same in ((2, 16), (4, 32)):
            v, vals = 0, []
            for f in flags:
                if f & short:
                    v += d[q] if f & same else -d[q]
                    q += 1
                elif not f & same:
                    v += self.s16(q)
                    q += 2
                vals.append(v)
            coords.append(vals)
        out, s = [], 0
        for e in ends:
            out.append([(coords[0][i], coords[1][i], flags[i] & 1) for i in range(s, e + 1)])
            s = e + 1
        return out


def flatten(contour, steps=6):
    """A TrueType contour (quadratic curves, implied on-curve points) as a closed polygon."""
    if len(contour) < 2:
        return []
    k = next((i for i, pt in enumerate(contour) if pt[2]), None)
    if k is None:                                             # no point on the curve: start between two
        a, b = contour[-1], contour[0]
        pts = [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 1)] + contour
    else:
        pts = contour[k:] + contour[:k]
    out, ctrl = [(pts[0][0], pts[0][1])], None

    def quad(p0, c, p1):
        for i in range(1, steps + 1):
            u = i / steps
            out.append(((1 - u) ** 2 * p0[0] + 2 * (1 - u) * u * c[0] + u * u * p1[0],
                        (1 - u) ** 2 * p0[1] + 2 * (1 - u) * u * c[1] + u * u * p1[1]))
    for pt in pts[1:] + pts[:1]:
        if pt[2]:
            if ctrl is None:
                out.append((pt[0], pt[1]))
            else:
                quad(out[-1], ctrl, pt)
                ctrl = None
        elif ctrl is None:
            ctrl = pt
        else:
            mid = ((ctrl[0] + pt[0]) / 2, (ctrl[1] + pt[1]) / 2)
            quad(out[-1], ctrl, mid)
            ctrl = pt
    return out


class CaptionFont:
    """Measures, wraps and rasterizes caption lines at CAPTION_PX."""

    def __init__(self, font):
        self.f = font
        self.s = CAPTION_PX / font.upem
        self.fit("")

    def fit(self, texts):
        """Line height from the font's ascender and descender, raised to the real outline of these texts
        (stacked accents such as a circumflex with an acute often rise above the ascender)."""
        top, bottom = max(self.f.ascent, 1), min(self.f.descent, 0)
        for ch in set("".join(texts)):
            for cont in self.f.contours(self.f.glyph(ch)):
                ys = [pt[1] for pt in cont]
                top, bottom = max(top, max(ys)), min(bottom, min(ys))
        self.asc = math.ceil(top * self.s)
        self.line_h = self.asc + math.ceil(-bottom * self.s) + 2

    def check(self, text, label):
        missing = sorted({ch for ch in text if not ch.isspace() and not self.f.glyph(ch)})
        if missing:
            raise BadInput(f"caption {label}: the font has no glyph for {' '.join(missing)}; pass a --font that "
                           f"covers the language")

    def width(self, text):
        return math.ceil(sum(self.f.advance(self.f.glyph(ch)) for ch in text) * self.s)

    def wrap(self, text, w):
        lines = []
        for word in text.split():
            if lines and self.width(lines[-1] + " " + word) <= w:
                lines[-1] += " " + word
            else:
                lines.append(word)
        return lines

    def raster(self, text):
        """(width, coverage rows) of one line; coverage 0..SUPERSAMPLE**2 per pixel, baseline at self.asc."""
        ss, s, pen, edges = SUPERSAMPLE, self.s, 0.0, []
        for ch in text:
            g = self.f.glyph(ch)
            for cont in self.f.contours(g):
                poly = flatten(cont)
                for (x0, y0), (x1, y1) in zip(poly, poly[1:] + poly[:1]):
                    if y0 != y1:
                        edges.append((pen + x0 * s, y0 * s, pen + x1 * s, y1 * s))
            pen += self.f.advance(g) * s
        w = max(1, math.ceil(pen))
        cov = [[0] * w for _ in range(self.line_h)]
        for sy in range(self.line_h * ss):
            yc = self.asc - (sy + 0.5) / ss                     # font space, y up, baseline 0
            xs = sorted((x0 + (yc - y0) / (y1 - y0) * (x1 - x0), 1 if y1 > y0 else -1)
                        for x0, y0, x1, y1 in edges if min(y0, y1) <= yc < max(y0, y1))
            wind, row = 0, cov[sy // ss]
            for (xa, dw), (xb, _) in zip(xs, xs[1:]):
                wind += dw
                if wind:                                       # non-zero winding: inside
                    for sx in range(max(0, math.ceil(xa * ss - 0.5)), min(w * ss, math.ceil(xb * ss - 0.5))):
                        row[sx // ss] += 1
        return w, cov


def load_font(path):
    """The caption font: --font, or the first common system font found."""
    if path:
        if not path.is_file():
            raise BadInput(f"font not found: {path}")
        return CaptionFont(Font(path))
    windir = os.environ.get("WINDIR", "C:/Windows")
    for guess in FONT_GUESSES:
        f = Path(guess.format(windir=windir))
        if f.is_file():
            return CaptionFont(Font(f))
    raise BadInput("--caption needs a TrueType font and no common system font was found: pass --font FILE.ttf")


def write_png(path: Path, w, h, pixels):
    """pixels: bytearray of RGB, row by row."""
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += pixels[y * stride:(y + 1) * stride]

    def chunk(kind, body):
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(bytes(raw), 6)) + chunk(b"IEND", b""))
    try:
        path.write_bytes(data)
    except OSError as e:
        raise BadInput(f"{path}: cannot write ({e})")


def text_size(text, scale):
    return ((len(text) * 6 - 1) * scale if text else 0), 7 * scale


def parse_hex(s):
    s = s.lstrip("#")
    if len(s) != 6 or any(c not in "0123456789abcdefABCDEF" for c in s):
        raise BadInput(f"--bg must be a colour like 808080, got {s!r}")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def parse_zooms(s):
    try:
        zooms = [int(v) for v in s.split(",") if v.strip()]
    except ValueError:
        zooms = []
    if not zooms or any(z < 1 or z > 16 for z in zooms):
        raise BadInput(f"--zoom must be whole numbers 1-16 separated by commas, got {s!r}")
    return zooms


def parse_labels(s, n, default=lambda k: chr(ord("A") + k), flag="--labels"):
    if s is None:
        labels = [default(k) for k in range(n)]
        if any(len(lab) > 4 or any(c not in FONT for c in lab) for lab in labels):
            raise BadInput(f"more than 26 rows or columns; pass {flag}")
        return labels
    labels = [v.strip().upper() for v in s.split(",")]
    if len(labels) != n:
        raise BadInput(f"{flag} has {len(labels)} entries for {n} {'rows' if flag == '--row-labels' else 'columns'}")
    for lab in labels:
        if not lab or len(lab) > 4 or any(c not in FONT for c in lab):
            raise BadInput(f"label {lab!r}: use 1-4 characters from A-Z, 0-9 and '-' (the sheet's bitmap font); "
                           f"put longer text, or text in another language, in a --caption (columns) or "
                           f"--row-caption (rows), and in the message to the owner")
    return labels


def diff_box(a, b):
    """(changed pixels, share of the image, bbox or None) between two images of the same size."""
    n, x0, y0, x1, y1 = 0, a[0], a[1], -1, -1
    for y, (row_a, row_b) in enumerate(zip(a[2], b[2])):
        for x, (p, q) in enumerate(zip(row_a, row_b)):
            if p != q:
                n += 1
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
    total = a[0] * a[1]
    return n, (n / total if total else 0.0), ([x0, y0, x1, y1] if n else None)


def box_pct(n, bbox):
    """Changed share inside the bounding box of the changes: how much of the changed region really changed."""
    return round(100.0 * n / ((bbox[2] - bbox[0] + 1) * (bbox[3] - bbox[1] + 1)), 2) if bbox else None


DIFF_MARK = (255, 0, 255, 255)


def darken(p, bg):
    """A pixel blended over the background, then at 30 % brightness."""
    r, g, b, a = p
    if a < 255:
        r, g, b = ((c * a + k * (255 - a)) // 255 for c, k in zip((r, g, b), bg))
    return (r * 3 // 10, g * 3 // 10, b * 3 // 10, 255)


def diff_image(base, img, bg):
    """(mask image, changed pixels, bbox or None): img darkened, pixels that differ from base in magenta."""
    w, h = img[0], img[1]
    rows, n, x0, y0, x1, y1 = [], 0, w, h, -1, -1
    for y in range(h):
        row = []
        for x in range(w):
            p = img[2][y][x]
            if p != base[2][y][x]:
                n += 1
                x0, y0, x1, y1 = min(x0, x), min(y0, y), max(x1, x), max(y1, y)
                row.append(DIFF_MARK)
            else:
                row.append(darken(p, bg))
        rows.append(row)
    return (w, h, rows), n, ([x0, y0, x1, y1] if n else None)


class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h, self.bg = w, h, bg
        self.px = bytearray(bytes(bg) * (w * h))

    def image(self, x0, y0, img, z):
        w, h, rows = img
        br, bgc, bb = self.bg
        for y in range(h):
            line = bytearray()
            for (r, g, b, a) in rows[y]:
                if a < 255:
                    r = (r * a + br * (255 - a)) // 255
                    g = (g * a + bgc * (255 - a)) // 255
                    b = (b * a + bb * (255 - a)) // 255
                line += bytes((r, g, b)) * z
            for dy in range(z):
                i = ((y0 + y * z + dy) * self.w + x0) * 3
                self.px[i:i + len(line)] = line

    def coverage(self, x0, y0, cov, color):
        """Blend color over the canvas by a coverage raster (0..SUPERSAMPLE**2)."""
        full = SUPERSAMPLE * SUPERSAMPLE
        for dy, row in enumerate(cov):
            for dx, c in enumerate(row):
                if c:
                    i = ((y0 + dy) * self.w + x0 + dx) * 3
                    c = min(c, full)
                    for k in range(3):
                        self.px[i + k] = (color[k] * c + self.px[i + k] * (full - c)) // full

    def text(self, x0, y0, text, scale, color):
        block = bytes(color) * scale
        for n, ch in enumerate(text):
            for gy, bits in enumerate(FONT[ch]):
                for gx, bit in enumerate(bits):
                    if bit == "1":
                        x = x0 + (n * 6 + gx) * scale
                        for dy in range(scale):
                            i = ((y0 + gy * scale + dy) * self.w + x) * 3
                            self.px[i:i + len(block)] = block


def foot_line(img):
    """Lowest row holding an opaque pixel (the asset's foot line); the bottom row when none does."""
    for y in range(img[1] - 1, -1, -1):
        if any(p[3] for p in img[2][y]):
            return y
    return img[1] - 1


def bottom_rows_change(base, img, n):
    """(first row compared, changed pixels, bbox or None) over the baseline's foot line, the n-1 rows above
    it and every row below it. Same size assumed."""
    y0 = max(0, foot_line(base) - n + 1)
    changed, x0, by0, x1, y1 = 0, img[0], img[1], -1, -1
    for y in range(y0, img[1]):
        for x, (p, q) in enumerate(zip(base[2][y], img[2][y])):
            if p != q:
                changed += 1
                x0, by0, x1, y1 = min(x0, x), min(by0, y), max(x1, x), max(y1, y)
    return y0, changed, ([x0, by0, x1, y1] if changed else None)


def build(out, sheet_rows, col_labels, bg, appended=(), captions=None, font=None, row_captions=None):
    """sheet_rows: (row label, zoom, one image or None per column); col_labels go under the columns;
    appended: (label, image) rows under the column labels, at x1; captions: text or None per column;
    row_captions: text or None per sheet row, drawn under the row label.
    Returns (w, h, layout) with each column's x range and each row's y range in sheet pixels."""
    ink = (17, 17, 17) if (0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]) > 127 else (238, 238, 238)
    label_w = max(text_size(name, ZOOM_SCALE)[0] for name in [r[0] for r in sheet_rows] + [n for n, _ in appended])
    row_captions = row_captions or [None] * len(sheet_rows)
    for cap in row_captions:
        if cap:
            widest = max(font.width(word) for word in cap.split())
            label_w = max(label_w, min(font.width(cap), max(ROW_CAPTION_MAX_W, widest)))
    row_cap_lines = [font.wrap(cap, label_w) if cap else [] for cap in row_captions]
    label_text_w = label_w
    label_w += GAP
    col_w = [text_size(lab, LETTER_SCALE)[0] for lab in col_labels]
    for _, z, imgs in sheet_rows:
        for j, img in enumerate(imgs):
            if img:
                col_w[j] = max(col_w[j], img[0] * z)
    captions = captions or [None] * len(col_labels)
    for j, cap in enumerate(captions):
        if cap:
            widest = max(font.width(word) for word in cap.split())
            col_w[j] = max(col_w[j], min(font.width(cap), max(CAPTION_MAX_W, widest)))
    cap_lines = [font.wrap(cap, cw) if cap else [] for cap, cw in zip(captions, col_w)]
    cap_h = max(len(lines) for lines in cap_lines) * font.line_h if any(cap_lines) else 0
    row_h = []
    for (name, z, imgs), lines in zip(sheet_rows, row_cap_lines):
        rh = max([img[1] * z for img in imgs if img] or [0])
        if lines:
            rh = max(rh, text_size(name, ZOOM_SCALE)[1] + ROW_CAPTION_GAP + len(lines) * font.line_h)
        row_h.append(rh)
    w = MARGIN + label_w + sum(col_w) + GAP * (len(col_labels) - 1) + MARGIN
    h = MARGIN + sum(row_h) + GAP * len(sheet_rows) + 7 * LETTER_SCALE + MARGIN + (GAP // 2 + cap_h if cap_h else 0)
    for _, img in appended:
        w = max(w, MARGIN + label_w + img[0] + MARGIN)
        h += GAP + max(img[1], text_size("X", ZOOM_SCALE)[1])
    if w > MAX_SIDE or h > MAX_SIDE:
        raise BadInput(f"the sheet would be {w}x{h} px (limit {MAX_SIDE}); use fewer zooms, images or frames")
    cv = Canvas(w, h, bg)
    layout = {"columns": [], "rows": [], "appended": []}
    x = MARGIN + label_w
    for lab, cw in zip(col_labels, col_w):
        layout["columns"].append({"label": lab, "x": [x, x + cw - 1]})
        x += cw + GAP
    y = MARGIN
    for (name, z, imgs), rh, lines in zip(sheet_rows, row_h, row_cap_lines):
        _, th = text_size(name, ZOOM_SCALE)
        block = th + (ROW_CAPTION_GAP + len(lines) * font.line_h if lines else 0)
        ty = y + max(0, (rh - block) // 2)
        cv.text(MARGIN, ty, name, ZOOM_SCALE, ink)
        for n, line in enumerate(lines):
            _, cov = font.raster(line)
            cv.coverage(MARGIN, ty + th + ROW_CAPTION_GAP + n * font.line_h, [r[:label_text_w] for r in cov], ink)
        layout["rows"].append({"label": name, "zoom": z, "y": [y, y + rh - 1]})
        x = MARGIN + label_w
        for img, cw in zip(imgs, col_w):
            if img:
                cv.image(x + (cw - img[0] * z) // 2, y + rh - img[1] * z, img, z)
            x += cw + GAP
        y += rh + GAP
    x = MARGIN + label_w
    for lab, cw in zip(col_labels, col_w):
        lw, _ = text_size(lab, LETTER_SCALE)
        cv.text(x + (cw - lw) // 2, y, lab, LETTER_SCALE, ink)
        x += cw + GAP
    y += 7 * LETTER_SCALE
    if cap_h:
        y += GAP // 2
        x = MARGIN + label_w
        for lines, cw in zip(cap_lines, col_w):
            for n, line in enumerate(lines):
                lw, cov = font.raster(line)
                cv.coverage(x + max(0, (cw - lw) // 2), y + n * font.line_h, [r[:cw] for r in cov], ink)
            x += cw + GAP
        y += cap_h
    for name, img in appended:
        y += GAP
        cv.text(MARGIN, y, name, ZOOM_SCALE, ink)
        layout["appended"].append({"label": name, "y": [y, y + img[1] - 1]})
        cv.image(MARGIN + label_w, y, img, 1)
        y += max(img[1], text_size(name, ZOOM_SCALE)[1])
    write_png(out, w, h, cv.px)
    return w, h, layout


def parse_crop(s):
    try:
        box = [int(v) for v in s.split(",")]
    except ValueError:
        box = []
    if len(box) != 4 or min(box) < 0 or box[0] > box[2] or box[1] > box[3]:
        raise BadInput(f"--crop must be X0,Y0,X1,Y1 (whole numbers, inclusive, X0<=X1, Y0<=Y1), got {s!r}")
    return box


def crop(img, box, path):
    x0, y0, x1, y1 = box
    if x1 >= img[0] or y1 >= img[1]:
        raise BadInput(f"{path}: {img[0]}x{img[1]} is too small for --crop {x0},{y0},{x1},{y1}")
    return x1 - x0 + 1, y1 - y0 + 1, [row[x0:x1 + 1] for row in img[2][y0:y1 + 1]]


def parse_captions(values, known, flag="--caption", what="column"):
    """LABEL=TEXT values -> {label: text}."""
    caps = {}
    for v in values or []:
        lab, sep, text = v.partition("=")
        lab, text = lab.strip().upper(), unicodedata.normalize("NFC", text.strip())
        if not sep or not text:
            raise BadInput(f"{flag} must be LABEL=TEXT, got {v!r}")
        if lab not in known:
            raise BadInput(f"{flag} {lab}: no {what} has that label ({what}s: {', '.join(known)})")
        if lab in caps:
            raise BadInput(f"{flag} {lab} is given twice")
        caps[lab] = text
    return caps


def caption_font(groups, font_path):
    """The font for every caption group ({label: text} dicts), checked and fitted; None when no captions."""
    if not any(groups):
        return None
    font = load_font(font_path)
    for caps in groups:
        for lab, text in caps.items():
            font.check(text, lab)
    font.fit([text for caps in groups for text in caps.values()])
    return font


def tagged(values, prefix):
    """IMG[:LABEL] arguments -> [(path, label)]; a colon followed by a path separator is part of the path
    (C:\\art\\a.png), and so is a one-letter prefix (a drive)."""
    out = []
    for k, v in enumerate(values or []):
        path, label = v, f"{prefix}{k + 1}"
        head, sep, tail = v.rpartition(":")
        if sep and head and len(head) > 1 and tail and "/" not in tail and "\\" not in tail:
            path, label = head, tail
        out.append((Path(path), parse_labels(label, 1, flag=f"label for {v!r}")[0]))
    return out


def cut_strip(img, fw, path):
    if img[0] % fw:
        raise BadInput(f"{path}: {img[0]} px wide is not a whole number of frames {fw} px wide "
                       f"({img[0] / fw:.2f} frames)")
    return [(fw, img[1], [row[x:x + fw] for row in img[2]]) for x in range(0, img[0], fw)]


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path, help="the sheet PNG to write")
    ap.add_argument("images", type=Path, nargs="+", help="one PNG per option (grid: per cell; strip: per row)")
    ap.add_argument("--zoom", help="whole-number zooms, one row each (default 1,2,3; grid and strip: one zoom, "
                                   "default 3)")
    ap.add_argument("--bg", default="808080", help="background colour as hex (default 808080)")
    ap.add_argument("--labels", help="comma-separated column labels instead of A, B, C ... (1-4 of A-Z 0-9 -)")
    ap.add_argument("--cols", type=int, metavar="N", help="grid: images given row by row, N states per asset")
    ap.add_argument("--strip", type=int, metavar="FRAME_W",
                    help="each image is a strip of frames FRAME_W art pixels wide: one row per strip")
    ap.add_argument("--row-labels", help="comma-separated row labels for --cols and --strip")
    ap.add_argument("--min-diff", type=float, default=1.0, metavar="PCT",
                    help="options of the same size must differ in at least this %% of pixels (default 1.0)")
    ap.add_argument("--diff", action="store_true",
                    help="the first image (of each row) is the baseline: mark what every other image changed")
    ap.add_argument("--keep-rows", type=int, metavar="N",
                    help="every other image keeps the baseline's foot line and the N-1 rows above it")
    ap.add_argument("--ref", action="append", metavar="IMG[:LABEL]",
                    help="a reference shown beside the options, never diffed or checked (repeatable)")
    ap.add_argument("--append", action="append", metavar="IMG[:LABEL]",
                    help="a row under the sheet holding IMG at x1, e.g. a capture crop (repeatable)")
    ap.add_argument("--caption", action="append", metavar="LABEL=TEXT",
                    help="a caption in any language under that column (repeatable); drawn with --font")
    ap.add_argument("--font", type=Path, metavar="FILE", help="TrueType font for captions (.ttf or .ttc)")
    ap.add_argument("--row-caption", action="append", metavar="LABEL=TEXT",
                    help="a caption in any language under that row's label, with --cols or --strip (repeatable)")
    ap.add_argument("--crop", metavar="X0,Y0,X1,Y1",
                    help="cut every compared image to this box (inclusive) before diffing and checking")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="notes fail too")
    a = ap.parse_args()
    problems, notes, diffs, kept = [], [], [], []
    mode = "strip" if a.strip is not None else "grid" if a.cols is not None else "options"
    try:
        if a.out.suffix.lower() != ".png":
            raise BadInput(f"the sheet must be a .png file: {a.out}")
        if not a.out.resolve().parent.is_dir():
            raise BadInput(f"folder for the sheet not found: {a.out.parent}")
        if a.cols is not None and a.strip is not None:
            raise BadInput("use --cols or --strip, not both")
        if a.row_labels is not None and mode == "options":
            raise BadInput("--row-labels needs --cols or --strip")
        if a.row_caption and mode == "options":
            raise BadInput("--row-caption needs --cols or --strip (option rows are zooms)")
        if a.cols is not None and a.cols < 1 or a.strip is not None and a.strip < 1:
            raise BadInput("--cols and --strip must be at least 1")
        if a.keep_rows is not None and a.keep_rows < 1:
            raise BadInput("--keep-rows must be at least 1")
        if a.crop is not None and mode == "strip":
            raise BadInput("--crop does not work with --strip: crop the strip itself")
        zooms, bg = parse_zooms(a.zoom or ("1,2,3" if mode == "options" else "3")), parse_hex(a.bg)
        if mode != "options" and len(zooms) > 1:
            raise BadInput(f"--{mode if mode == 'strip' else 'cols'} draws one zoom: pass one --zoom value")
        images = []
        for p in a.images:
            if not p.is_file():
                raise BadInput(f"image not found: {p}")
            images.append(read_png(p))
        if a.crop is not None:
            box = parse_crop(a.crop)
            images = [crop(img, box, p) for img, p in zip(images, a.images)]
        refs, appended = tagged(a.ref, "R"), tagged(a.append, "C")
        for p, _ in refs + appended:
            if not p.is_file():
                raise BadInput(f"image not found: {p}")
        refs = [(p, lab, read_png(p)) for p, lab in refs]
        appended = [(p, lab, read_png(p)) for p, lab in appended]
        # cells[i][j] = (image, path, frame number or None) or None; row i, column j
        if mode == "options":
            cells = [[(img, p, None) for img, p in zip(images, a.images)]]
            labels = parse_labels(a.labels, len(images))
            row_labels = [None]
        elif mode == "grid":
            if len(images) % a.cols:
                raise BadInput(f"{len(images)} images do not fill rows of {a.cols} (--cols): give every asset "
                               f"all {a.cols} states")
            cells = [[(images[i + j], a.images[i + j], None) for j in range(a.cols)]
                     for i in range(0, len(images), a.cols)]
            labels = parse_labels(a.labels, a.cols)
            row_labels = parse_labels(a.row_labels, len(cells), lambda k: str(k + 1), "--row-labels")
        else:
            strips = [cut_strip(img, a.strip, p) for img, p in zip(images, a.images)]
            n = max(len(s) for s in strips)
            cells = [[(f, p, k + 1) for k, f in enumerate(s)] + [None] * (n - len(s)) for s, p in zip(strips, a.images)]
            labels = parse_labels(a.labels, n, lambda k: str(k + 1))
            row_labels = parse_labels(a.row_labels, len(cells), lambda k: chr(ord("A") + k), "--row-labels")

        def name(i, j):
            return labels[j] if row_labels[i] is None else f"{row_labels[i]}/{labels[j]}"

        if mode != "strip":
            for i, row in enumerate(cells):
                for j in range(len(row)):
                    for k in range(j + 1, len(row)):
                        if row[j][0][:2] == row[k][0][:2]:
                            n_px, share, bbox = diff_box(row[j][0], row[k][0])
                            share *= 100.0
                            if share < a.min_diff:
                                where = (f"; {n_px} px in the box x {bbox[0]}-{bbox[2]}, y {bbox[1]}-{bbox[3]} "
                                         f"({box_pct(n_px, bbox)}% of the box)" if bbox else "; 0 px")
                                problems.append({
                                    "code": "near-identical",
                                    "message": f"{name(i, j)} and {name(i, k)} differ in {share:.2f}% of their "
                                               f"pixels (under {a.min_diff}%){where}",
                                    "bbox": bbox,
                                    "fix": "drop one, or make the difference big enough to see at x1; when the "
                                           "options are meant to differ only in a small feature (a brow, a mouth), "
                                           "measure that feature: " + (f"--crop {','.join(map(str, bbox))} (the box "
                                           "above, widened to the feature) and judge it at x4-x6" if bbox else
                                           "the images are the same")})
        n_options = len(images) - (1 if a.diff or a.keep_rows else 0)
        if mode == "options" and n_options > MAX_OPTIONS:
            notes.append({"code": "too-many-options",
                          "message": f"{n_options} options besides the baseline and references; an owner compares "
                                     f"at most {MAX_OPTIONS} well",
                          "fix": "cut to the 2-4 that really differ, or split the sheet"})
        if (a.diff or a.keep_rows) and not any(c for row in cells for c in row[1:]):
            raise BadInput(f"--{'diff' if a.diff else 'keep-rows'} needs a baseline and at least one other image")
        diff_rows = []
        for i, row in enumerate(cells):
            base = row[0][0]
            drow = [(base[0], base[1], [[darken(p, bg) for p in r] for r in base[2]])] if a.diff else None
            for j, c in enumerate(row[1:], 1):
                if c is None:
                    if drow is not None:
                        drow.append(None)
                    continue
                img, where = c[0], {} if row_labels[i] is None else {"row": row_labels[i]}
                same_size = img[:2] == base[:2]
                if a.diff:
                    if same_size:
                        mask, n, bbox = diff_image(base, img, bg)
                        drow.append(mask)
                        diffs.append({"label": labels[j], **where, "baseline": labels[0], "changed": n,
                                      "changed_pct": round(100.0 * n / (img[0] * img[1]), 2), "bbox": bbox,
                                      "box_pct": box_pct(n, bbox)})
                    else:
                        drow.append(None)
                        diffs.append({"label": labels[j], **where, "baseline": labels[0], "changed": None,
                                      "changed_pct": None, "bbox": None, "box_pct": None})
                        notes.append({"code": "diff-size-mismatch",
                                      "message": f"{name(i, j)} is {img[0]}x{img[1]}, the baseline {name(i, 0)} is "
                                                 f"{base[0]}x{base[1]}: no diff",
                                      "fix": "export both versions at the same size (same crop) to compare them"})
                if a.keep_rows:
                    entry = {"label": labels[j], **where, "baseline": labels[0], "from_y": None, "changed": None,
                             "bbox": None}
                    kept.append(entry)
                    if not same_size:
                        problems.append({
                            "code": "bottom-rows-changed",
                            "message": f"{name(i, j)} is {img[0]}x{img[1]}, the baseline {name(i, 0)} is "
                                       f"{base[0]}x{base[1]}: a derived state that changes size moves its anchor",
                            "fix": "keep the approved asset's canvas size, anchor and foot line; draw the change "
                                   "inside it"})
                        continue
                    y0, n, bbox = bottom_rows_change(base, img, a.keep_rows)
                    entry.update({"from_y": y0, "changed": n, "bbox": bbox})
                    if n:
                        problems.append({
                            "code": "bottom-rows-changed",
                            "message": f"{name(i, j)} changes {n} px of the bottom rows of {name(i, 0)} (rows "
                                       f"{y0}-{base[1] - 1}, box x {bbox[0]}-{bbox[2]}, y {bbox[1]}-{bbox[3]})",
                            "fix": "a derived state keeps the approved foot line, outline and contact shadow: "
                                   "redraw only above them, or lower --keep-rows if the owner wants the base changed"})
            diff_rows.append(drow)
        z, ref_imgs, no_refs = max(zooms), [r[2] for r in refs], [None] * len(refs)
        col_labels = labels + [r[1] for r in refs]
        caps = parse_captions(a.caption, col_labels)
        row_caps = parse_captions(a.row_caption, [lab for lab in row_labels if lab is not None], "--row-caption",
                                  "row")
        font = caption_font([caps, row_caps], a.font)
        sheet_row_caps = []
        if mode == "options":
            sheet_rows = [(f"x{zz}", zz, [c[0] for c in cells[0]] + ref_imgs) for zz in zooms]
            if a.diff:
                sheet_rows.append(("DIFF", z, diff_rows[0] + no_refs))
        else:
            sheet_rows = []
            for i, row in enumerate(cells):
                sheet_rows.append((row_labels[i], z, [c[0] if c else None for c in row] + (no_refs if i else ref_imgs)))
                sheet_row_caps.append(row_caps.get(row_labels[i]))
                if a.diff:
                    sheet_rows.append(("DIFF", z, diff_rows[i] + no_refs))
                    sheet_row_caps.append(None)
        w, h, layout = build(a.out, sheet_rows, col_labels, bg, [(lab, img) for _, lab, img in appended],
                             [caps.get(lab) for lab in col_labels], font, sheet_row_caps or None)
    except BadInput as e:
        if a.json:
            print(json.dumps({"tool": "compare_sheet", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}")
        sys.exit(2)

    failed = bool(problems) or (a.strict and bool(notes))
    if a.json:
        rep = {"tool": "compare_sheet", "out": str(a.out), "mode": mode, "size": [w, h], "zooms": zooms}
        if mode == "options":
            rep["columns"] = [{"label": lab, "path": str(c[1]), "size": list(c[0][:2])}
                              for lab, c in zip(labels, cells[0])]
        else:
            rep["columns"] = [{"label": lab} for lab in labels]
        for col in rep["columns"]:
            if col["label"] in caps:
                col["caption"] = caps[col["label"]]
            rep["rows"] = [dict({"label": rl, "cells": [None if c is None else {"label": lab, "path": str(c[1]),
                                                                                 "size": list(c[0][:2]),
                                                                                 **({"frame": c[2]} if c[2] else {})}
                                                         for lab, c in zip(labels, row)]},
                                **({"caption": row_caps[rl]} if rl in row_caps else {}))
                           for rl, row in zip(row_labels, cells)]
        rep["refs"] = [dict({"label": lab, "path": str(p), "size": list(img[:2])},
                            **({"caption": caps[lab]} if lab in caps else {})) for p, lab, img in refs]
        rep["crop"] = parse_crop(a.crop) if a.crop is not None else None
        rep["layout"] = layout
        rep["appended"] = [{"label": lab, "path": str(p), "size": list(img[:2])} for p, lab, img in appended]
        rep.update({"diff": diffs if a.diff else None, "keep_rows": kept if a.keep_rows else None,
                    "problems": problems, "notes": notes, "ok": not failed})
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        extra = {"options": "", "grid": f" · grid {len(cells)}x{len(labels)}",
                 "strip": f" · {len(cells)} strips, frames {a.strip} px"}[mode]
        print(f"compare_sheet · {a.out} {w}x{h} · zooms " + ",".join(f"x{z}" for z in zooms) + extra
              + (" · diff row" if a.diff else "") + (f" · crop {a.crop}" if a.crop else ""))
        for i, row in enumerate(cells):
            if mode == "strip":
                n = sum(1 for c in row if c)
                print(f"  {row_labels[i]:4} {row[0][1]} {n} frames of {row[0][0][0]}x{row[0][0][1]}")
                continue
            for j, c in enumerate(row):
                print(f"  {name(i, j):{4 if mode == 'options' else 9}} {c[1]} {c[0][0]}x{c[0][1]}")
        for kind, items in (("ref", refs), ("append", appended)):
            for p, lab, img in items:
                print(f"  {lab:4} {p} {img[0]}x{img[1]} ({kind}, not checked)")

        def who(d):
            return f"{d['row']}/{d['label']} vs {d['row']}/{d['baseline']}" if "row" in d \
                else f"{d['label']} vs {d['baseline']}"
        for d in diffs:
            if d["changed"] is None:
                continue
            box = (f"box x {d['bbox'][0]}-{d['bbox'][2]}, y {d['bbox'][1]}-{d['bbox'][3]} "
                   f"({d['box_pct']}% of the box changed)" if d["bbox"] else "no change")
            print(f"  diff {who(d)}: {d['changed_pct']}% changed ({d['changed']} px) · {box}")
        for d in kept:
            if d["changed"] == 0:
                print(f"  keep {who(d)}: rows {d['from_y']} and below unchanged")
        for kind, items in (("PROBLEM", problems), ("note", notes)):
            for it in items:
                print(f"{kind:7} [{it['code']}] {it['message']}\n        fix: {it['fix']}")
        print(f"{len(problems)} problems · {len(notes)} notes")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
