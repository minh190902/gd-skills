#!/usr/bin/env python3
"""Put art variants side by side at whole-number zooms, with a big letter under each, for the owner to pick.

  python -I compare_sheet.py OUT.png IMG [IMG ...] [--zoom 1,2,3] [--bg HEX] [--labels A,B,C]
                             [--min-diff PCT] [--diff] [--json] [--strict]

OUT.png is the sheet to write (its folder must exist). Each IMG is one option, one column: put the
current version first when there is one, so the owner compares against what ships now. Each zoom is one
row, nearest-neighbour only (one art pixel becomes z x z screen pixels, never smoothed). Images sit on
the row's bottom line (feet on one ground line) and are centred in their column. Under each column is
a big letter: A, B, C ... or the --labels given (letters, digits and "-" only, up to 4 characters
each). Transparent and semi-transparent pixels are blended over the background colour (--bg, default
808080, a neutral grey that shows dark outlines and light highlights alike; try the game's ground
colour too). The left edge of each row shows its zoom ("x2"). PNG reading and writing is stdlib only.

--diff: the first image is the baseline (the old or current version). One more row, labelled DIFF and
drawn at the largest zoom, shows each other option as a darkened copy with every pixel that differs
from the baseline in bright magenta (the baseline column shows the darkened baseline). For each option
the output gives the changed pixels, their share, and the bounding box of the changes in art pixels
(x0, y0, x1, y1, inclusive); "bbox": null when nothing changed. Use it before reviewing two versions of
one asset: review what changed, not what both share. Only images of the baseline's size are compared.

There is no configuration: the sheet is a one-off for a review message.

Checks (problem = exit 1; note = exit 1 only with --strict):
  near-identical      problem  two options of the same size differ in fewer than PCT % of their pixels
                               (--min-diff, default 1.0): the owner cannot see a real choice; drop one
                               or make the difference real
  too-many-options    note     more than 4 options: an owner compares at most 4 well; split the sheet
  diff-size-mismatch  note     with --diff, an option is not the baseline's size: no diff for it (crop or
                               export both versions at the same size to compare them)
The sheet is written even when a check fails.

Exit codes: 0 = sheet written, no problems; 1 = sheet written, problems found (notes too with
--strict); 2 = an input is missing or not a readable PNG, bad arguments, or the sheet would be larger
than 8192 px on a side (use fewer zooms or fewer options).
"""
import argparse
import importlib.util
import json
import struct
import sys
import zlib
from pathlib import Path

MAX_SIDE = 8192
MAX_OPTIONS = 4
MARGIN = 16
GAP = 24
LETTER_SCALE = 8          # 5x7 glyph -> 40x56 px letters
ZOOM_SCALE = 3            # row labels "x2"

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


def parse_labels(s, n):
    if s is None:
        if n > 26:
            raise BadInput("more than 26 options; pass --labels")
        return [chr(ord("A") + i) for i in range(n)]
    labels = [v.strip().upper() for v in s.split(",")]
    if len(labels) != n:
        raise BadInput(f"--labels has {len(labels)} entries for {n} images")
    for lab in labels:
        if not lab or len(lab) > 4 or any(c not in FONT for c in lab):
            raise BadInput(f"label {lab!r}: use 1-4 letters, digits or '-'")
    return labels


def diff_share(a, b):
    """Share of pixels that differ between two images of the same size."""
    total = diff = 0
    for row_a, row_b in zip(a[2], b[2]):
        for p, q in zip(row_a, row_b):
            total += 1
            diff += p != q
    return diff / total if total else 0.0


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


def build(out, images, zooms, bg, labels, diff_row=None):
    """diff_row: None, or one image (or None for no diff) per column, drawn at the largest zoom."""
    ink = (17, 17, 17) if (0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]) > 127 else (238, 238, 238)
    zmax = max(zooms)
    rows = [(f"x{z}", z, images) for z in zooms]
    if diff_row is not None:
        rows.append(("DIFF", zmax, diff_row))
    label_w = max(text_size(name, ZOOM_SCALE)[0] for name, _, _ in rows) + GAP
    col_w = [max(img[0] * zmax, text_size(lab, LETTER_SCALE)[0]) for img, lab in zip(images, labels)]
    row_h = [max([img[1] * z for img in imgs if img] or [0]) for _, z, imgs in rows]
    w = MARGIN + label_w + sum(col_w) + GAP * (len(images) - 1) + MARGIN
    h = MARGIN + sum(row_h) + GAP * len(rows) + 7 * LETTER_SCALE + MARGIN
    if w > MAX_SIDE or h > MAX_SIDE:
        raise BadInput(f"the sheet would be {w}x{h} px (limit {MAX_SIDE}); use fewer zooms or fewer options")
    cv = Canvas(w, h, bg)
    y = MARGIN
    for (name, z, imgs), rh in zip(rows, row_h):
        _, th = text_size(name, ZOOM_SCALE)
        cv.text(MARGIN, y + max(0, (rh - th) // 2), name, ZOOM_SCALE, ink)
        x = MARGIN + label_w
        for img, cw in zip(imgs, col_w):
            if img:
                cv.image(x + (cw - img[0] * z) // 2, y + rh - img[1] * z, img, z)
            x += cw + GAP
        y += rh + GAP
    x = MARGIN + label_w
    for lab, cw in zip(labels, col_w):
        lw, _ = text_size(lab, LETTER_SCALE)
        cv.text(x + (cw - lw) // 2, y, lab, LETTER_SCALE, ink)
        x += cw + GAP
    write_png(out, w, h, cv.px)
    return w, h


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path, help="the sheet PNG to write")
    ap.add_argument("images", type=Path, nargs="+", help="one PNG per option")
    ap.add_argument("--zoom", default="1,2,3", help="whole-number zooms, one row each (default 1,2,3)")
    ap.add_argument("--bg", default="808080", help="background colour as hex (default 808080)")
    ap.add_argument("--labels", help="comma-separated labels instead of A, B, C ...")
    ap.add_argument("--min-diff", type=float, default=1.0, metavar="PCT",
                    help="options of the same size must differ in at least this %% of pixels (default 1.0)")
    ap.add_argument("--diff", action="store_true",
                    help="the first image is the baseline: add a row marking what each option changed")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="notes fail too")
    a = ap.parse_args()
    problems, notes, diffs, diff_row = [], [], [], None
    try:
        if a.out.suffix.lower() != ".png":
            raise BadInput(f"the sheet must be a .png file: {a.out}")
        if not a.out.resolve().parent.is_dir():
            raise BadInput(f"folder for the sheet not found: {a.out.parent}")
        zooms, bg = parse_zooms(a.zoom), parse_hex(a.bg)
        labels = parse_labels(a.labels, len(a.images))
        images = []
        for p in a.images:
            if not p.is_file():
                raise BadInput(f"image not found: {p}")
            images.append(read_png(p))
        for i in range(len(images)):
            for j in range(i + 1, len(images)):
                if images[i][:2] == images[j][:2]:
                    share = 100.0 * diff_share(images[i], images[j])
                    if share < a.min_diff:
                        problems.append({
                            "code": "near-identical",
                            "message": f"{labels[i]} and {labels[j]} differ in {share:.2f}% of their pixels "
                                       f"(under {a.min_diff}%)",
                            "fix": "drop one, or make the difference big enough to see at x1"})
        if len(images) > MAX_OPTIONS:
            notes.append({"code": "too-many-options",
                          "message": f"{len(images)} options; an owner compares at most {MAX_OPTIONS} well",
                          "fix": "cut to the 2-4 that really differ, or split the sheet"})
        if a.diff:
            if len(images) < 2:
                raise BadInput("--diff needs a baseline and at least one other image")
            base = images[0]
            diff_row = [(base[0], base[1], [[darken(p, bg) for p in row] for row in base[2]])]
            for lab, img in zip(labels[1:], images[1:]):
                if img[:2] != base[:2]:
                    diff_row.append(None)
                    diffs.append({"label": lab, "baseline": labels[0], "changed": None, "changed_pct": None,
                                  "bbox": None})
                    notes.append({"code": "diff-size-mismatch",
                                  "message": f"{lab} is {img[0]}x{img[1]}, the baseline {labels[0]} is "
                                             f"{base[0]}x{base[1]}: no diff",
                                  "fix": "export both versions at the same size (same crop) to compare them"})
                    continue
                mask, n, bbox = diff_image(base, img, bg)
                diff_row.append(mask)
                diffs.append({"label": lab, "baseline": labels[0], "changed": n,
                              "changed_pct": round(100.0 * n / (img[0] * img[1]), 2), "bbox": bbox})
        w, h = build(a.out, images, zooms, bg, labels, diff_row)
    except BadInput as e:
        if a.json:
            print(json.dumps({"tool": "compare_sheet", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}")
        sys.exit(2)

    failed = bool(problems) or (a.strict and bool(notes))
    if a.json:
        print(json.dumps({"tool": "compare_sheet", "out": str(a.out), "size": [w, h], "zooms": zooms,
                          "columns": [{"label": lab, "path": str(p), "size": list(img[:2])}
                                      for lab, p, img in zip(labels, a.images, images)],
                          "diff": diffs if a.diff else None,
                          "problems": problems, "notes": notes, "ok": not failed},
                         ensure_ascii=False, indent=2))
    else:
        print(f"compare_sheet · {a.out} {w}x{h} · zooms " + ",".join(f"x{z}" for z in zooms)
              + (" · diff row" if a.diff else ""))
        for lab, p, img in zip(labels, a.images, images):
            print(f"  {lab:4} {p} {img[0]}x{img[1]}")
        for d in diffs:
            if d["changed"] is None:
                continue
            box = (f"box x {d['bbox'][0]}-{d['bbox'][2]}, y {d['bbox'][1]}-{d['bbox'][3]}" if d["bbox"]
                   else "no change")
            print(f"  diff {d['label']} vs {d['baseline']}: {d['changed_pct']}% changed ({d['changed']} px) · {box}")
        for kind, items in (("PROBLEM", problems), ("note", notes)):
            for it in items:
                print(f"{kind:7} [{it['code']}] {it['message']}\n        fix: {it['fix']}")
        print(f"{len(problems)} problems · {len(notes)} notes")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
