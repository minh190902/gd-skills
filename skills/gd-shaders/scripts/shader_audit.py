#!/usr/bin/env python3
"""Audit a game's shaders and texture settings against its art style; check images against its palette.

  python -I shader_audit.py GAME_ROOT [--images PATH ...] [--palette FILE] [--json] [--strict] [--config PATH]

GAME_ROOT is the game folder (a Godot project, or any folder that holds text shaders). The script reads
shader files (.gdshader .gdshaderinc .glsl .frag .fs .vert .vs .shader .hlsl .cginc .wgsl) in any engine.
It also reads the texture settings each engine keeps outside the shaders:
  Godot  project.godot and the texture-filter settings in scripts and scenes
  Unity  texture import settings in Assets/**/*.meta (filterMode, enableMipMap, textureCompression),
         when the root has ProjectSettings/ProjectVersion.txt or an Assets folder
  Web    [pixel] WebGL texParameter calls and 2D canvas smoothing in .js/.ts/.html/.css
With --images it decodes PNG files (any color type, 1-16 bit, not interlaced) and counts pixels outside
the palette.

Configuration: the "shaders" object of docs/design/gd.config.json (a gd.config.json at the game root is
read when the design dir has none, or pass --config). Every key is optional:
  style         "pixel" (hard pixel edges, nearest filtering) or "smooth" (default)
  palette       palette file, relative to the game root: .png (every non-transparent color in it),
                .hex or .txt (one RRGGBB per line), .gpl (GIMP palette), .json (a list of "#rrggbb" or
                [r, g, b], or an object holding such a list under "colors" or "palette").
                Setting a palette means the game is palette-locked: every drawn color must be in it.
  lookup_names  sampler names that hold lookup tables and must use nearest filtering
                (default ["lut", "palette", "pal", "ramp"]; matched as a whole word part: lut_bac, pal2)
  paths         folders to scan, relative to the game root (default ["."])
  exclude       folder names to skip (default [".git", ".godot", ".import", "addons", "node_modules",
                "Library", "Temp", "dist", "build"])
  tolerance     0-255: how far a literal color in a shader may be from a palette color (default 1)
  image_tolerance  0-255: the same for image pixels (default 0)

Checks (problem = exit 1; note = exit 1 only with --strict):
  lut-filter      problem  a lookup sampler (lookup_names) without filter_nearest: neighbors blend
  linear-filter   problem  [pixel] a sampler with filter_linear*, or WebGL LINEAR filtering: edges blur
  color-equality  problem  == or != on colors: float colors rarely compare equal; use distance() < eps
  off-palette     problem  [palette] a literal color written to the output is not in the palette
  key-color       note     [palette] a literal color used as a key in distance() is not in the palette
  blend           note     [palette] mix/smoothstep/modulate on the output can make colors outside it
  filter-default  problem  [pixel, Godot] the project default texture filter is linear and nothing sets
                           nearest; note when scripts or scenes set nearest themselves
  no-filter-hint  note     [pixel] a sampler without a filter hint depends on the node or project default
  unity-filter    problem  [Unity] a texture imported with Bilinear/Trilinear filtering in a pixel game,
                           or a lookup texture (lookup_names in its file name) not set to Point
  mipmaps         note     [Unity, pixel] a texture with mipmaps on: sprites drawn at 1:1 go soft
  compression     note     [Unity, palette] a compressed texture: compression shifts colors off the palette
  canvas-smoothing note    [web, pixel] a 2D canvas or a canvas element with no smoothing switched off
                           (imageSmoothingEnabled = false, image-rendering: pixelated, or pixelArt: true)
  off-palette-pixels problem  [--images] opaque pixels whose color is not in the palette
  partial-alpha   note     [--images, pixel] pixels that are neither transparent nor opaque

Exit codes: 0 = no problems, 1 = problems found (notes too with --strict), 2 = target missing, bad
config, unreadable palette or image, or --images without a palette.
"""
import argparse
import json
import re
import struct
import sys
import zlib
from pathlib import Path

SHADER_EXT = {".gdshader", ".gdshaderinc", ".glsl", ".frag", ".fs", ".vert", ".vs", ".shader", ".hlsl",
              ".cginc", ".wgsl"}
DEFAULTS = {
    "style": "smooth",
    "palette": None,
    "lookup_names": ["lut", "palette", "pal", "ramp"],
    "paths": ["."],
    "exclude": [".git", ".godot", ".import", "addons", "node_modules", "Library", "Temp", "dist", "build"],
    "tolerance": 1,
    "image_tolerance": 0,
}
TYPES = {"style": str, "palette": (str, type(None)), "lookup_names": list, "paths": list, "exclude": list,
         "tolerance": int, "image_tolerance": int}

RE_SAMPLER = re.compile(r"\buniform\s+(?:highp\s+|mediump\s+|lowp\s+)?(?:sampler2D\w*|Texture2D\w*|texture_2d\w*)"
                        r"\s+(\w+)\s*(?::\s*([^;=]+))?")
RE_COLOR_EQ = re.compile(r"(\.(?:rgba?|xyzw?)\b|\bvec[34]\s*\([^()]*\))\s*[!=]=(?!=)"
                         r"|[!=]=\s*(?:vec[34]\s*\(|\w+\.(?:rgba?|xyzw?)\b)")
RE_VEC = re.compile(r"\b(?:vec|float|half)([34])\s*\(([^()]*)\)(\s*/\s*255(?:\.0*)?)?")
RE_NUM = re.compile(r"^\s*[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?f?\s*$")
RE_OUTPUT = re.compile(r"\b(?:COLOR|ALBEDO|EMISSION|FragColor|gl_FragColor|out_color)\b|\.rgba?\s*=[^=]")
RE_BLEND = re.compile(r"\b(mix|smoothstep|lerp)\s*\(|\*\s*COLOR\b|\bCOLOR\s*\*|\bMODULATE\b")
RE_NEAREST_CODE = re.compile(r"TEXTURE_FILTER_NEAREST|DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST"
                             r"|^\s*texture_filter\s*=\s*[13]\s*$|canvas_item_default_texture_filter\s*=\s*0\s*$")


IMAGE_EXT = {".png", ".psd", ".tga", ".bmp", ".gif", ".jpg", ".jpeg", ".tif", ".tiff", ".exr", ".aseprite"}
WEB_CODE = {".js", ".mjs", ".ts", ".jsx", ".tsx", ".html", ".htm", ".css", ".svelte", ".vue"}
RE_GL_LINEAR = re.compile(r"texParameter[if]\s*\([^)]*_FILTER\s*,[^)]*\bLINEAR\w*")
RE_CANVAS = re.compile(r"getContext\s*\(\s*['\"](?:2d|webgl2?)['\"]|<canvas\b")
RE_CTX2D = re.compile(r"getContext\s*\(\s*['\"]2d['\"]")
RE_NO_SMOOTH = re.compile(r"imageSmoothingEnabled\s*=\s*false|pixelArt\s*:\s*true")
RE_PIXELATED = re.compile(r"image-rendering\s*:\s*(?:pixelated|crisp-edges)|imageRendering\s*=\s*['\"]pixelated"
                          r"|pixelArt\s*:\s*true")


class BadInput(Exception):
    pass


# ---------------------------------------------------------------- PNG (stdlib only)
def read_png(path: Path):
    """Return (width, height, list of (r, g, b, a)) with 8-bit channels."""
    data = path.read_bytes()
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
    bpp = max(1, channels * depth // 8)                 # bytes per pixel for filtering
    stride = (w * channels * depth + 7) // 8
    rows, prev, i = [], bytearray(stride), 0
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
        rows.append(line)
        prev = line

    def samples(line):
        if depth == 8:
            return list(line)
        if depth == 16:
            return [line[k] for k in range(0, len(line), 2)]            # high byte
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
    pixels = []
    for line in rows:
        s = samples(line)[:w * channels]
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
            pixels.append((r, g, b, a))
    return w, h, pixels


# ---------------------------------------------------------------- palette
def parse_hex(token):
    t = token.strip().lstrip("#")
    if t.lower().startswith("0x"):
        t = t[2:]
    if len(t) == 8:                                     # RRGGBBAA: drop alpha
        t = t[:6]
    if not re.fullmatch(r"[0-9a-fA-F]{6}", t):
        return None
    return tuple(int(t[k:k + 2], 16) for k in (0, 2, 4))


def load_palette(path: Path):
    if not path.is_file():
        raise BadInput(f"palette not found: {path}")
    ext = path.suffix.lower()
    colors = set()
    if ext == ".png":
        _w, _h, px = read_png(path)
        colors = {p[:3] for p in px if p[3] > 0}
    elif ext == ".json":
        try:
            data = json.loads(path.read_text(encoding="utf-8-sig"))
        except ValueError as e:
            raise BadInput(f"{path}: invalid JSON ({e})")
        if isinstance(data, dict):
            data = data.get("colors", data.get("palette"))
        if not isinstance(data, list):
            raise BadInput(f"{path}: expected a list of colors, or an object with 'colors' or 'palette'")
        for item in data:
            if isinstance(item, str) and parse_hex(item):
                colors.add(parse_hex(item))
            elif isinstance(item, list) and len(item) >= 3 and all(isinstance(v, int) for v in item[:3]):
                colors.add(tuple(item[:3]))
            else:
                raise BadInput(f"{path}: cannot read color {item!r}")
    elif ext == ".gpl":
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            parts = line.split()
            if len(parts) >= 3 and all(p.isdigit() for p in parts[:3]):
                colors.add(tuple(int(p) for p in parts[:3]))
    else:                                               # .hex, .txt and anything line based
        for n, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = line.split(";")[0].split("//")[0].strip()
            if not line:
                continue
            c = parse_hex(line)
            if c is None:
                raise BadInput(f"{path}:{n}: expected RRGGBB, found {line!r}")
            colors.add(c)
    if not colors:
        raise BadInput(f"{path}: palette has no colors")
    return colors


def nearest(color, palette):
    best, bd = None, None
    for p in palette:
        d = max(abs(color[0] - p[0]), abs(color[1] - p[1]), abs(color[2] - p[2]))
        if bd is None or d < bd:
            best, bd = p, d
    return best, bd


def hexc(c):
    return "#%02x%02x%02x" % tuple(c[:3])


# ---------------------------------------------------------------- config
def load_config(root: Path, explicit):
    candidates = [explicit] if explicit else [root / "docs" / "design" / "gd.config.json", root / "gd.config.json"]
    cfg = dict(DEFAULTS)
    for p in candidates:
        if p and Path(p).is_file():
            try:
                data = json.loads(Path(p).read_text(encoding="utf-8-sig"))
            except ValueError as e:
                raise BadInput(f"{p}: invalid JSON ({e})")
            section = data.get("shaders", {}) if isinstance(data, dict) else None
            if not isinstance(section, dict):
                raise BadInput(f"{p}: 'shaders' must be an object")
            for k, v in section.items():
                if k not in TYPES:
                    raise BadInput(f"{p}: unknown key shaders.{k} (known: {', '.join(sorted(TYPES))})")
                if not isinstance(v, TYPES[k]) or isinstance(v, bool):
                    raise BadInput(f"{p}: shaders.{k} has the wrong type")
            if section.get("style", "smooth") not in ("pixel", "smooth"):
                raise BadInput(f"{p}: shaders.style must be 'pixel' or 'smooth'")
            for k in ("tolerance", "image_tolerance"):
                if k in section and not 0 <= section[k] <= 255:
                    raise BadInput(f"{p}: shaders.{k} must be 0-255")
            cfg.update(section)
            cfg["_path"] = str(p)
            return cfg
        if explicit:
            raise BadInput(f"config not found: {p}")
    return cfg


# ---------------------------------------------------------------- shader scan
def strip_comments(text):
    """Blank out // and /* */ comments, keeping line numbers and columns."""
    out, i, n = [], 0, len(text)
    while i < n:
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            out.append(" " * (j - i))
            i = j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
            out.append(re.sub(r"[^\n]", " ", text[i:j]))
            i = j
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def literal_colors(line):
    """Yield (color 0-255, literal text) for numeric vec3/vec4 literals on a line."""
    for m in RE_VEC.finditer(line):
        args = [a for a in m.group(2).split(",")]
        if not args or not all(RE_NUM.match(a) for a in args):
            continue
        vals = [float(a.strip().rstrip("f")) for a in args]
        if len(vals) == 1:
            vals = vals * 3
        vals = vals[:3]
        if len(vals) < 3:
            continue
        if m.group(3):
            rgb = vals
        elif all(0.0 <= v <= 1.0 for v in vals):
            rgb = [v * 255.0 for v in vals]
        else:
            continue
        yield tuple(int(round(v)) for v in rgb), m.group(0).strip()


def is_lookup(name, lookup_names):
    parts = [p for p in re.split(r"[_\d]+", name.lower()) if p]
    return any(p in lookup_names for p in parts)


class Audit:
    def __init__(self, root, cfg, palette, strict):
        self.root, self.cfg, self.palette, self.strict = root, cfg, palette, strict
        self.problems, self.notes, self.files, self.images = [], [], [], []
        self.web_files = 0
        self.lookup = [n.lower() for n in cfg["lookup_names"]]

    def add(self, kind, code, path, line, msg, fix):
        rel = self._show(path) if path.is_absolute() else path.as_posix()
        (self.problems if kind == "problem" else self.notes).append(
            {"code": code, "path": rel, "line": line, "message": msg, "fix": fix})

    def walk(self, exts):
        excl = set(self.cfg["exclude"])
        for base in self.cfg["paths"]:
            top = (self.root / base).resolve()
            if not top.exists():
                raise BadInput(f"shaders.paths entry not found: {base}")
            for p in sorted(top.rglob("*")):
                if p.is_file() and p.suffix.lower() in exts and not excl.intersection(p.relative_to(self.root).parts):
                    yield p

    def scan_shader(self, path):
        text = strip_comments(path.read_text(encoding="utf-8-sig", errors="replace"))
        pixel, pal = self.cfg["style"] == "pixel", self.palette is not None
        blend_seen = set()
        for n, line in enumerate(text.splitlines(), 1):
            m = RE_SAMPLER.search(line)
            if m:
                name, hints = m.group(1), (m.group(2) or "")
                nearest_hint = "filter_nearest" in hints
                if is_lookup(name, self.lookup) and not nearest_hint and "hint_screen_texture" not in hints:
                    self.add("problem", "lut-filter", path, n,
                             f"lookup sampler '{name}' is not filtered nearest: reads between entries blend two colors",
                             f"declare it `uniform sampler2D {name} : filter_nearest;` and read it with texelFetch")
                elif pixel and "filter_linear" in hints:
                    self.add("problem", "linear-filter", path, n,
                             f"sampler '{name}' uses linear filtering in a pixel-art game: edges blur",
                             "use filter_nearest (add _mipmap only for textures drawn smaller than 1:1)")
                elif pixel and "filter_" not in hints:
                    self.add("note", "no-filter-hint", path, n,
                             f"sampler '{name}' has no filter hint: it depends on the node or project default",
                             "state filter_nearest so the shader does not change when the default does")
            if RE_COLOR_EQ.search(line):
                self.add("problem", "color-equality", path, n,
                         "colors compared with == or !=: float colors almost never compare exactly equal",
                         "compare with distance(a, b) < 0.004 (about 1/255), or compare palette indices")
            if not pal:
                continue
            for color, lit in literal_colors(line):
                near, d = nearest(color, self.palette)
                if d <= self.cfg["tolerance"]:
                    continue
                if "distance(" in line or "length(" in line:
                    self.add("note", "key-color", path, n,
                             f"key color {lit} = {hexc(color)} is not in the palette (nearest {hexc(near)}, off by {d})",
                             "fine if the key comes from a UI layer drawn outside the palette; otherwise use the palette color")
                elif RE_OUTPUT.search(line):
                    self.add("problem", "off-palette", path, n,
                             f"writes {lit} = {hexc(color)}, which is not in the palette (nearest {hexc(near)}, off by {d})",
                             f"use the palette color {hexc(near)}, or read it from the palette texture by index")
            bm = RE_BLEND.search(line)
            if bm and RE_OUTPUT.search(line) or bm and re.search(r"\bc(?:ol(?:or)?)?\s*(?:\*=|=)", line):
                op = bm.group(1) or bm.group(0).strip()
                if op not in blend_seen:
                    blend_seen.add(op)
                    self.add("note", "blend", path, n,
                             f"'{op}' on the output color can produce colors outside the palette",
                             "remap through the palette instead (a LUT row per variant), or render a screenshot "
                             "and check it with --images")

    def scan_godot(self):
        proj = self.root / "project.godot"
        if not proj.is_file() or self.cfg["style"] != "pixel":
            return
        val = None
        for line in proj.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            m = re.match(r"\s*textures/canvas_textures/default_texture_filter\s*=\s*(\d+)", line)
            if m:
                val = int(m.group(1))
        if val in (0, 3):                               # Nearest, Nearest Mipmap
            return
        setters = []
        for p in self.walk({".gd", ".cs", ".tscn", ".tres"}):
            for n, line in enumerate(p.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
                if RE_NEAREST_CODE.search(line):
                    setters.append(f"{p.relative_to(self.root).as_posix()}:{n}")
        state = "is linear (Godot's default)" if val is None else f"is {val} (linear)"
        if setters:
            more = f" (+{len(setters) - 3} more)" if len(setters) > 3 else ""
            self.add("note", "filter-default", proj, 0,
                     f"the project default texture filter {state}; nearest is set in code at "
                     f"{', '.join(setters[:3])}{more}, so any node or viewport outside those blurs",
                     "set Rendering > Textures > Canvas Textures > Default Texture Filter to Nearest")
        else:
            self.add("problem", "filter-default", proj, 0,
                     f"the project default texture filter {state} and nothing sets nearest: pixel art blurs",
                     "set Rendering > Textures > Canvas Textures > Default Texture Filter to Nearest")

    def is_unity(self):
        return (self.root / "ProjectSettings" / "ProjectVersion.txt").is_file() or (self.root / "Assets").is_dir()

    def scan_unity(self):
        if not self.is_unity():
            return
        pixel, pal = self.cfg["style"] == "pixel", self.palette is not None
        for meta in self.walk({".meta"}):
            img = Path(meta.name[:-5])
            if img.suffix.lower() not in IMAGE_EXT:
                continue
            lines = meta.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            if not any(ln.startswith("TextureImporter:") for ln in lines):
                continue

            def field(key):
                for n, ln in enumerate(lines, 1):
                    m = re.match(rf"\s*{key}:\s*(-?\d+)\s*$", ln)
                    if m:
                        return int(m.group(1)), n
                return None, 0

            fm, fm_line = field("filterMode")
            lookup = is_lookup(img.stem, self.lookup)
            if fm is not None and fm != 0 and (pixel or lookup):
                kind = "Bilinear" if fm in (-1, 1) else "Trilinear" if fm == 2 else str(fm)
                why = ("lookup texture: reads between entries blend two colors" if lookup
                       else "pixel art blurs and gains colors on every edge")
                self.add("problem", "unity-filter", meta, fm_line,
                         f"{img.name} is imported with filterMode {kind}: {why}",
                         "set Filter Mode to Point (no filter) in the texture import settings")
            mip, mip_line = field("enableMipMap")
            if pixel and mip == 1:
                self.add("note", "mipmaps", meta, mip_line,
                         f"{img.name} generates mipmaps: a sprite drawn at 1:1 or larger can go soft",
                         "turn Generate Mip Maps off unless the texture is drawn smaller than its size (3D, zoom-out)")
            comp, comp_line = field("textureCompression")
            if pal and comp not in (None, 0):
                self.add("note", "compression", meta, comp_line,
                         f"{img.name} is compressed: block compression shifts colors off the palette",
                         "set Compression to None for palette-locked sprites and lookup textures")

    def scan_web(self):
        files = list(self.walk(WEB_CODE))
        self.web_files = len(files)
        if self.cfg["style"] != "pixel":
            return
        canvases, ctx2d, no_smooth, pixelated = [], [], False, False
        for p in files:
            text = strip_comments(p.read_text(encoding="utf-8-sig", errors="replace"))
            for n, line in enumerate(text.splitlines(), 1):
                if RE_GL_LINEAR.search(line):
                    self.add("problem", "linear-filter", p, n,
                             "WebGL texture filter set to LINEAR in a pixel-art game: edges blur",
                             "use gl.NEAREST for TEXTURE_MIN_FILTER and TEXTURE_MAG_FILTER")
                if RE_CANVAS.search(line):
                    canvases.append((p, n))
                if RE_CTX2D.search(line):
                    ctx2d.append((p, n))
                no_smooth = no_smooth or bool(RE_NO_SMOOTH.search(line))
                pixelated = pixelated or bool(RE_PIXELATED.search(line))
        if ctx2d and not no_smooth:
            self.add("note", "canvas-smoothing", *ctx2d[0],
                     "a 2D canvas context is created but imageSmoothingEnabled is never set to false: "
                     "drawImage scales sprites with blur",
                     "set ctx.imageSmoothingEnabled = false after getContext('2d') (and after every canvas resize)")
        if canvases and not pixelated:
            self.add("note", "canvas-smoothing", *canvases[0],
                     "a canvas is used but nothing sets image-rendering: pixelated: the browser blurs it "
                     "when the page scales it",
                     "add `canvas { image-rendering: pixelated; }` and scale by whole numbers")

    def check_images(self, targets):
        tol = self.cfg["image_tolerance"]
        files = []
        for t in targets:
            p = Path(t)
            p = p if p.is_absolute() else (Path.cwd() / p)
            if p.is_dir():
                files += sorted(q for q in p.rglob("*.png"))
            elif p.is_file():
                files.append(p)
            else:
                raise BadInput(f"image not found: {t}")
        cache = {}
        for f in files:
            w, h, px = read_png(f)
            off, partial, opaque = {}, 0, 0
            for r, g, b, a in px:
                if a == 0:
                    continue
                if a < 255:
                    partial += 1
                opaque += 1
                c = (r, g, b)
                if c not in self.palette:
                    if tol:
                        if c not in cache:
                            cache[c] = nearest(c, self.palette)[1] <= tol
                        if cache[c]:
                            continue
                    off[c] = off.get(c, 0) + 1
            n_off = sum(off.values())
            shown = self._show(f)
            rec = {"path": shown, "size": [w, h], "pixels": opaque, "off_palette": n_off,
                   "off_colors": len(off), "partial_alpha": partial}
            self.images.append(rec)
            if n_off:
                top = sorted(off.items(), key=lambda kv: -kv[1])[:5]
                desc = ", ".join(f"{hexc(c)}×{k} (nearest {hexc(nearest(c, self.palette)[0])})" for c, k in top)
                self.add("problem", "off-palette-pixels", Path(shown), 0,
                         f"{n_off} of {opaque} pixels use {len(off)} colors outside the palette: {desc}",
                         "find the shader or blend that made them (blend notes above); remap through the palette")
            if partial and self.cfg["style"] == "pixel":
                self.add("note", "partial-alpha", Path(shown), 0,
                         f"{partial} pixels are semi-transparent",
                         "pixel art usually keeps alpha 0 or 255; fade with a dither pattern instead of alpha")

    def _show(self, f):
        try:
            return f.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return f.as_posix()

    def run(self, images):
        for p in self.walk(SHADER_EXT):
            self.files.append(p.relative_to(self.root).as_posix())
            self.scan_shader(p)
        self.scan_godot()
        self.scan_unity()
        self.scan_web()
        if images:
            self.check_images(images)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", type=Path, help="game root")
    ap.add_argument("--images", nargs="+", metavar="PATH", help="PNG files or folders to check against the palette")
    ap.add_argument("--palette", type=Path, help="palette file (overrides shaders.palette)")
    ap.add_argument("--config", type=Path)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="notes fail too")
    a = ap.parse_args()
    try:
        root = a.target.resolve()
        if not root.is_dir():
            raise BadInput(f"target is not a folder: {a.target}")
        cfg = load_config(root, a.config)
        pal_path = a.palette.resolve() if a.palette else (root / cfg["palette"] if cfg["palette"] else None)
        palette = load_palette(pal_path) if pal_path else None
        if a.images and palette is None:
            raise BadInput("--images needs a palette: set shaders.palette in gd.config.json or pass --palette")
        audit = Audit(root, cfg, palette, a.strict)
        audit.run(a.images)
        if not audit.files and not (root / "project.godot").is_file() and not audit.is_unity() \
                and not audit.web_files and not a.images:
            raise BadInput(f"no shader files, project.godot, Unity project or web code under {a.target}")
    except (BadInput, OSError) as e:
        if a.json:
            print(json.dumps({"tool": "shader_audit", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}")
        sys.exit(2)

    failed = bool(audit.problems) or (a.strict and bool(audit.notes))
    if a.json:
        print(json.dumps({"tool": "shader_audit", "style": cfg["style"],
                          "palette_colors": len(palette) if palette else None,
                          "shaders": audit.files, "images": audit.images,
                          "problems": audit.problems, "notes": audit.notes, "ok": not failed},
                         ensure_ascii=False, indent=2))
    else:
        pal = f"{len(palette)} palette colors" if palette else "no palette (not palette-locked)"
        print(f"shader_audit · style {cfg['style']} · {pal} · {len(audit.files)} shader files"
              + (f" · {len(audit.images)} images" if a.images else ""))
        for kind, items in (("PROBLEM", audit.problems), ("note", audit.notes)):
            for it in items:
                loc = it["path"] + (f":{it['line']}" if it["line"] else "")
                print(f"{kind:7} {loc} [{it['code']}] {it['message']}\n        fix: {it['fix']}")
        for im in audit.images:
            print(f"image   {im['path']} {im['size'][0]}x{im['size'][1]}: {im['off_palette']} of {im['pixels']} "
                  f"pixels off-palette")
        print(f"{len(audit.problems)} problems · {len(audit.notes)} notes")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
