#!/usr/bin/env python3
"""Put pose reference images on numbered sheets, so poses can be triaged and read by eye in a few looks.

  python -I contact_sheet.py OUT.png INPUT [INPUT ...] [--cols N] [--cell WxH] [--per-sheet N]
                             [--max-side PX] [--only 3,7,12] [--drop-small] [--near-dup BITS] [--grid N]
                             [--mirror 2,5] [--bg HEX] [--no-pillow] [--list] [--json] [--strict]

INPUT is an image file or a folder (its images, not recursive, sorted by file name). Images are
numbered 1, 2, 3 ... in that order, and an image keeps its number whatever is left off a sheet, so a
pose note can say "image 7" and mean one file. The number is drawn in a dark bar above each cell.
OUT.png is the sheet to write (its folder must exist); when the images need more than one sheet, the
sheets are OUT_01.png, OUT_02.png ... Keep the images and the sheets outside the game repo: they are
study material, not assets.

Two uses, one budget (each sheet is one image read by the agent):
- triage: every image small, 20 to a sheet (the defaults), to keep or drop by number;
- detail: only the kept ones, bigger, for example --only 3,7,12,18 --cols 2 --cell 600x700 --grid 8.

--cols N         cells per row (default 5).
--cell WxH       cell size in sheet pixels (default 240x320: most pose photos are portrait). Each image
                 is scaled down to fit its cell, never up, keeping its proportions.
--per-sheet N    images per sheet (default 20); 0 puts every image on one sheet.
--max-side PX    shrink the cells so no sheet is longer than PX on either side (default 1600, about what
                 an image model sees without downscaling; 0 = off).
--only LIST      place only these image numbers (the kept ones), numbering unchanged.
--drop-small     leave off images whose shorter side is under 300 px (listed as dropped).
--near-dup BITS  leave off an image whose 8x8 average hash is within BITS bits of an earlier one (same
                 photo resized or re-pinned; 5 is a good start; 0 = off, the default).
--grid N         dotted horizontal lines splitting each image into N equal bands (for example 8, about
                 one head height each for a standing adult filling the frame), to read heights as
                 fractions. Off by default.
--mirror LIST    numbers of images to flip left-right, so every figure faces the same way as the game's
                 facing before reading angles.
--bg HEX         background and the colour transparent pixels are blended over (default 808080).
--no-pillow      use only the standard library decoder (PNG only) even when Pillow is installed.
--list           also print one line per placed image (number, file, source); by default the text
                 output is one line per sheet plus the dropped numbers.

Decoding: with Pillow importable (it is not required), PNG, JPEG, WebP, GIF (first frame) and BMP are
read and EXIF rotation is applied. Without it, only non-interlaced PNG is read (stdlib zlib decoder):
convert other formats to PNG, or install Pillow. Note that `python -I` still sees Pillow installed in
the interpreter's site-packages, not one in the user site folder.

Sources: for every folder an image sits in, sources.json in that folder is read (see the skill's
templates/sources.json): {"topic": ..., "images": [{"file": "a.jpg", "url": "...", "by": "...",
"taken": "YYYY-MM-DD", "note": "..."}]}. The source URL of each image is printed next to its number.

Checks (problem = exit 1; note = exit 1 only with --strict):
- unreadable (problem): the image could not be decoded; it is left off the sheet.
- bad-sources (problem): sources.json is not valid JSON or has no "images" list.
- no-sources-file (note): a folder of images has no sources.json; record where each image came from.
- no-source (note): an image has no entry, or an entry without "url", in sources.json.
- small (note): the image's shorter side is under 300 px; hands and grips will not read.
- too-many (note): more than 40 images placed (two triage sheets); narrow the topic or read in a subagent.
Exit 2: an input is missing, the output folder is missing, a bad option, or no image could be read.

--json prints one object: {"tool": "contact_sheet", "out", "size", "backend", "cell", "sheets": [{"out", "size",
"images"}], "cells": [{"n", "sheet", "file", "source", "size", "box", "mirrored"}], "dropped": [{"n", "file",
"why", "like"}], "problems", "notes"}. "out" and "size" are the first sheet's; "box" is the image's place
on its sheet (x0, y0, x1, y1 inclusive), to crop one cell; "like" is the number a near-duplicate matches.
"""
import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
BAR = 30          # height of the number bar above each cell
GAP = 8           # space between cells and around the sheet
SMALL = 300       # shorter side below this is a "small" note
TOO_MANY = 40
DIGITS = {         # 3x5 bitmap digits, drawn at 4x
    "0": "111101101101111", "1": "010110010010111", "2": "111001111100111", "3": "111001111001111",
    "4": "101101111001001", "5": "111100111001111", "6": "111100111101111", "7": "111001001001001",
    "8": "111101111101111", "9": "111101111001111",
}
GRID_RGB = (255, 0, 200)


class BadInput(Exception):
    pass


# ---------------------------------------------------------------- PNG (stdlib only; same decoder as pixel_check.py)
def read_png(path: Path):
    """Return (width, height, list of rows of (r, g, b, a)) with 8-bit channels."""
    try:
        data = path.read_bytes()
    except OSError as e:
        raise BadInput(f"{path}: cannot read ({e})")
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise BadInput(f"{path}: not a PNG file (install Pillow to read JPEG/WebP, or convert to PNG)")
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
            else:
                r, g, b = px[0], px[1], px[2]
                a = px[3] if ctype == 6 else 255
            row.append((r, g, b, a))
        rows.append(row)
    return w, h, rows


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


# ---------------------------------------------------------------- loading and fitting
def fit_size(w, h, cw, ch):
    s = min(cw / w, ch / h, 1.0)
    return max(1, round(w * s)), max(1, round(h * s))


def load_stdlib(path: Path, cw, ch, bg):
    w, h, rows = read_png(path)
    nw, nh = fit_size(w, h, cw, ch)
    xs = [(x * w // nw, max(x * w // nw + 1, (x + 1) * w // nw)) for x in range(nw)]
    out = bytearray()
    for y in range(nh):
        y0, y1 = y * h // nh, max(y * h // nh + 1, (y + 1) * h // nh)
        band = rows[y0:y1]
        for x0, x1 in xs:
            acc, n = [0, 0, 0], 0
            for row in band:
                for r, g, b, a in row[x0:x1]:
                    acc[0] += (r * a + bg[0] * (255 - a)) // 255
                    acc[1] += (g * a + bg[1] * (255 - a)) // 255
                    acc[2] += (b * a + bg[2] * (255 - a)) // 255
                    n += 1
            out += bytes(v // n for v in acc)
    return (w, h), (nw, nh), out


def load_pillow(path: Path, cw, ch, bg):
    from PIL import Image, ImageOps   # optional dependency, checked by pillow_available()
    try:
        with Image.open(path) as im:
            im.seek(0)
            im = ImageOps.exif_transpose(im)
            src = im.size
            im = im.convert("RGBA")
            base = Image.new("RGBA", im.size, bg + (255,))
            im = Image.alpha_composite(base, im).convert("RGB")
            im.thumbnail((cw, ch), Image.LANCZOS)
            return src, im.size, bytearray(im.tobytes())
    except (OSError, ValueError, SyntaxError) as e:
        raise BadInput(f"{path}: cannot decode ({e})")


def pillow_available():
    try:
        import PIL.Image  # noqa: F401
        return True
    except ImportError:
        return False


# ---------------------------------------------------------------- sources
def read_sources(folder: Path, problems, notes, seen):
    if folder in seen:
        return seen[folder]
    p = folder / "sources.json"
    table = {}
    if not p.exists():
        notes.append({"kind": "no-sources-file", "path": str(folder),
                      "msg": f"{folder}: no sources.json; record the page URL of each image (templates/sources.json)"})
    else:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            images = data["images"]
            if not isinstance(images, list):
                raise TypeError("images is not a list")
            for e in images:
                if isinstance(e, dict) and e.get("file"):
                    table[e["file"]] = e
        except (ValueError, KeyError, TypeError) as e:
            problems.append({"kind": "bad-sources", "path": str(p),
                             "msg": f"{p}:1: not valid sources JSON ({e}); fix it from templates/sources.json"})
    seen[folder] = table
    return table


# ---------------------------------------------------------------- drawing
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bytes(bg) * (w * h))

    def fill(self, x0, y0, x1, y1, rgb):
        row = bytes(rgb) * (x1 - x0)
        for y in range(y0, y1):
            i = (y * self.w + x0) * 3
            self.px[i:i + len(row)] = row

    def blit(self, x0, y0, w, h, rgb, mirror):
        for y in range(h):
            line = rgb[y * w * 3:(y + 1) * w * 3]
            if mirror:
                line = b"".join(line[k:k + 3] for k in range((w - 1) * 3, -1, -3))
            i = ((y0 + y) * self.w + x0) * 3
            self.px[i:i + w * 3] = line

    def number(self, x, y, text, scale=4, rgb=(255, 255, 255)):
        for k, ch in enumerate(text):
            bits = DIGITS[ch]
            for j, bit in enumerate(bits):
                if bit == "1":
                    cx = x + k * 4 * scale + (j % 3) * scale
                    cy = y + (j // 3) * scale
                    self.fill(cx, cy, cx + scale, cy + scale, rgb)

    def dotted(self, x0, x1, y, rgb):
        for x in range(x0, x1, 2):
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)


def parse_cell(s):
    try:
        w, h = (int(v) for v in s.lower().split("x"))
    except ValueError:
        raise BadInput(f"--cell must be WxH, for example 300x400 (got '{s}')")
    if w < 40 or h < 40:
        raise BadInput("--cell must be at least 40x40")
    return w, h


def parse_hex(s):
    s = s.lstrip("#")
    if len(s) != 6:
        raise BadInput(f"--bg must be a 6-digit hex colour (got '{s}')")
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        raise BadInput(f"--bg must be a 6-digit hex colour (got '{s}')")


def parse_numbers(s, opt):
    if not s:
        return set()
    try:
        return {int(v) for v in s.split(",") if v.strip()}
    except ValueError:
        raise BadInput(f"{opt} takes image numbers like 2,5 (got '{s}')")


def parse_mirror(s):
    return parse_numbers(s, "--mirror")


def ahash(w, h, rgb):
    """64-bit average hash of a fitted RGB image (8x8 grey cells against their mean)."""
    cells = []
    for j in range(8):
        y0, y1 = j * h // 8, max(j * h // 8 + 1, (j + 1) * h // 8)
        for i in range(8):
            x0, x1 = i * w // 8, max(i * w // 8 + 1, (i + 1) * w // 8)
            acc = n = 0
            for y in range(y0, min(y1, h)):
                row = rgb[(y * w + x0) * 3:(y * w + min(x1, w)) * 3]
                acc += sum(row)
                n += len(row)
            cells.append(acc / max(1, n))
    mean = sum(cells) / 64
    return sum(1 << k for k, v in enumerate(cells) if v > mean)


def layout(cw, ch, cols, rows, max_side):
    """Shrink the cell so a sheet of cols x rows fits in max_side (0 = no limit)."""
    def size(w, h):
        return GAP + cols * (w + GAP), GAP + rows * (BAR + h + GAP)
    sw, sh = size(cw, ch)
    if max_side and max(sw, sh) > max_side:
        f = min((max_side - GAP - cols * GAP) / (cols * cw), (max_side - GAP - rows * (BAR + GAP)) / (rows * ch))
        cw, ch = max(40, int(cw * f)), max(40, int(ch * f))
    return cw, ch


def collect(inputs):
    files = []
    for raw in inputs:
        p = Path(raw)
        if p.is_dir():
            files += sorted((f for f in p.iterdir() if f.is_file() and f.suffix.lower() in IMAGE_EXT),
                            key=lambda f: f.name.lower())
        elif p.is_file():
            files.append(p)
        else:
            raise BadInput(f"{p}: no such file or folder")
    return files


def build(args):
    cw, ch = parse_cell(args.cell)
    bg = parse_hex(args.bg)
    mirror = parse_mirror(args.mirror)
    only = parse_numbers(args.only, "--only")
    if args.cols < 1:
        raise BadInput("--cols must be at least 1")
    if args.grid < 0 or args.per_sheet < 0 or args.max_side < 0 or args.near_dup < 0:
        raise BadInput("--grid, --per-sheet, --max-side and --near-dup must be 0 or more")
    out = Path(args.out)
    if not out.parent.exists():
        raise BadInput(f"{out.parent}: output folder does not exist")
    files = collect(args.inputs)
    if not files:
        raise BadInput("no images found in the inputs")
    for opt, nums in (("--mirror", mirror), ("--only", only)):
        unknown = sorted(n for n in nums if not 1 <= n <= len(files))
        if unknown:
            raise BadInput(f"{opt}: no image numbered {', '.join(map(str, unknown))} (1-{len(files)})")
    wanted = [(n, f) for n, f in enumerate(files, 1) if not only or n in only]
    count = len(wanted)
    per = args.per_sheet or count
    cols = min(args.cols, per, count)
    cw, ch = layout(cw, ch, cols, (min(per, count) + cols - 1) // cols, args.max_side)

    use_pillow = not args.no_pillow and pillow_available()
    loader = load_pillow if use_pillow else load_stdlib
    problems, notes, seen, loaded, dropped, hashes = [], [], {}, [], [], []
    for n, f in wanted:
        sources = read_sources(f.parent.resolve(), problems, notes, seen)
        try:
            src, size, rgb = loader(f, cw, ch, bg)
        except BadInput as e:
            problems.append({"kind": "unreadable", "path": str(f), "msg": f"{e}"})
            continue
        entry = sources.get(f.name)
        url = entry.get("url") if entry else None
        if not url and (f.parent.resolve() / "sources.json").exists():
            notes.append({"kind": "no-source", "path": str(f),
                          "msg": f"{f}: no url for '{f.name}' in sources.json; add the page it came from"})
        if min(src) < SMALL:
            if args.drop_small:
                dropped.append({"n": n, "file": str(f), "why": "small", "like": None})
                continue
            notes.append({"kind": "small", "path": str(f),
                          "msg": f"{f}: {src[0]}x{src[1]} px, shorter side under {SMALL}; open the pin for the large image"})
        if args.near_dup:
            h = ahash(size[0], size[1], rgb)
            like = next((m for m, g in hashes if bin(h ^ g).count("1") <= args.near_dup), None)
            if like is not None:
                dropped.append({"n": n, "file": str(f), "why": "near-duplicate", "like": like})
                continue
            hashes.append((n, h))
        loaded.append((n, f, src, size, rgb, url))
    if not loaded:
        raise BadInput("no image could be placed: " + "; ".join(
            [p["msg"] for p in problems] + [f"{d['n']} dropped ({d['why']})" for d in dropped]))
    if len(loaded) > TOO_MANY:
        notes.append({"kind": "too-many", "path": str(out),
                      "msg": f"{len(loaded)} images placed; narrow the topic, or read the sheets in a subagent"})

    pages = [loaded[i:i + per] for i in range(0, len(loaded), per)]
    cols = min(cols, max(len(pg) for pg in pages))
    sheets, cells = [], []
    for k_page, page in enumerate(pages):
        path = out if len(pages) == 1 else out.with_name(f"{out.stem}_{k_page + 1:02d}{out.suffix}")
        rows_n = (len(page) + cols - 1) // cols
        sw = GAP + cols * (cw + GAP)
        sh = GAP + rows_n * (BAR + ch + GAP)
        canvas = Canvas(sw, sh, bg)
        for k, (n, f, src, (w, h), rgb, url) in enumerate(page):
            cx = GAP + (k % cols) * (cw + GAP)
            cy = GAP + (k // cols) * (BAR + ch + GAP)
            canvas.fill(cx, cy, cx + cw, cy + BAR, (24, 24, 24))
            canvas.number(cx + 6, cy + 5, str(n))
            x0, y0 = cx + (cw - w) // 2, cy + BAR + (ch - h) // 2
            canvas.blit(x0, y0, w, h, rgb, n in mirror)
            for g in range(1, args.grid):
                canvas.dotted(x0, x0 + w, y0 + g * h // args.grid, GRID_RGB)
            cells.append({"n": n, "sheet": k_page + 1, "file": str(f), "source": url, "size": list(src),
                          "box": [x0, y0, x0 + w - 1, y0 + h - 1], "mirrored": n in mirror})
        write_png(path, sw, sh, canvas.px)
        sheets.append({"out": str(path), "size": [sw, sh], "images": [c[0] for c in page]})
    return {"tool": "contact_sheet", "out": sheets[0]["out"], "size": sheets[0]["size"],
            "backend": "pillow" if use_pillow else "stdlib", "cell": [cw, ch], "sheets": sheets,
            "cells": cells, "dropped": dropped, "problems": problems, "notes": notes}


def spans(nums):
    """[1, 2, 3, 7] -> '1-3, 7'"""
    out, start, prev = [], None, None
    for n in nums + [None]:
        if start is not None and (n is None or n != prev + 1):
            out.append(f"{start}" if start == prev else f"{start}-{prev}")
            start = None
        if n is not None and start is None:
            start = n
        prev = n
    return ", ".join(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Numbered contact sheet of pose reference images.")
    ap.add_argument("out")
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--cell", default="240x320")
    ap.add_argument("--per-sheet", type=int, default=20)
    ap.add_argument("--max-side", type=int, default=1600)
    ap.add_argument("--only", default="")
    ap.add_argument("--drop-small", action="store_true")
    ap.add_argument("--near-dup", type=int, default=0)
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--grid", type=int, default=0)
    ap.add_argument("--mirror", default="")
    ap.add_argument("--bg", default="808080")
    ap.add_argument("--no-pillow", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    try:
        rep = build(args)
    except BadInput as e:
        if args.json:
            print(json.dumps({"tool": "contact_sheet", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}")
        sys.exit(2)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=1))
    else:
        for sh in rep["sheets"]:
            print(f"{sh['out']}: images {spans(sh['images'])}, {sh['size'][0]}x{sh['size'][1]} px, "
                  f"cell {rep['cell'][0]}x{rep['cell'][1]} (decoder: {rep['backend']})")
        if rep["dropped"]:
            print("dropped: " + ", ".join(f"{d['n']} {d['why']}" + (f" of {d['like']}" if d["like"] else "")
                                          for d in rep["dropped"]))
        if args.list:
            for c in rep["cells"]:
                flip = " (mirrored)" if c["mirrored"] else ""
                print(f"  {c['n']:>2}  {Path(c['file']).name}{flip}  {c['source'] or '-'}")
        for p in rep["problems"]:
            print(f"PROBLEM {p['kind']}: {p['msg']}")
        for n in rep["notes"]:
            print(f"note {n['kind']}: {n['msg']}")
    bad = rep["problems"] or (args.strict and rep["notes"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
