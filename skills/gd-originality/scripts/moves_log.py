#!/usr/bin/env python3
"""Keep a game's originality log: the genre/setting defaults to avoid, and the main move behind each
off-default choice, so a fresh idea is checked against both before it is shown.

Usage (TARGET = the game root, the design dir, or the log file; a new .md path works for init/add/default):
  python -I moves_log.py TARGET init                           # create the log from the template
  python -I moves_log.py TARGET list [--only defaults|moves|tags] [--kind K] [--last N]
  python -I moves_log.py TARGET check --move "text #tag" [--kind K]
  python -I moves_log.py TARGET add --kind K --move "text #tag" [--where W] [--date YYYY-MM-DD]
  python -I moves_log.py TARGET default --kind K --move "text #tag"   # add a known default
  python -I moves_log.py TARGET remove --line N [--match TEXT] # strike one entry (line from list/check)
  --json prints one object instead of text; --strict makes notes fail too.

Exit codes: 0 ok · 1 problems found (check: matches a default or a recent move; with --strict also notes;
add: matches a banned default, nothing written)
· 2 log missing, not a log, bad config or bad input. A crash never exits 1.

The log is Markdown, one bullet per entry, under two headings (translatable, see config):
  ## Defaults
  - twist · the mentor turns out to be the villain #betrayal #mentor
  - horror · banned: jump scares (project rule) #jump-scare
  ## Moves
  - 2026-01-31 · enemy · the boss shows its next attack in its idle pose #telegraph · level 3
Fields are separated by " · ", " | ", "｜" or " ・ ". Moves: date · kind · move [· where]. Defaults: kind · text.
Bullets may be "-", "*", "+" or "1."; lines inside <!-- comments --> and code fences are ignored. Moves are
ordered by date, so the "last N" window holds even when lines were placed by hand.
A default whose text starts with "banned:" (or a configured prefix) is a thing the project forbids: check
reports it as banned and add refuses it.
Tags name the trope or mechanism (#betrayal, #countdown), not the content, a theme, the format or the layer.
In languages written without spaces, end a tag with a space or put it last. A tag right after a word
character of Latin script (style.md#palette) is a link anchor, not a tag.

Matching is a heuristic, not a judge. Text is NFKC-normalized and lowercased; Latin letters lose their
diacritics ("café" = "cafe", Vietnamese "đường" = "duong"); katakana is folded to hiragana. Two entries are similar when
  - they share tags: shared tags over the smaller tag set (one shared tag on a one-tag entry = 1.0), or
  - they share words: two words when the shorter text has three or fewer, three otherwise, scored over the
    smaller word set. Latin words lose a plural "s" and are cut to 6 letters; Korean words lose a
    trailing particle (블록을 = 블록; tags too); kanji and katakana runs are compared as character pairs
    (a single character counts alone); hiragana runs (particles, endings) are skipped. Small English,
    Vietnamese and Korean stopword lists are built in.
It cannot see negation, synonyms or verb endings. Every hit is a pair to look at, not a verdict; the
tags carry most of the matching.
Notes (exit 0 unless --strict): older look-alikes, the same tag on another layer, tags new to the log,
one kind or one theme (a tag or word) in more than half of the recent moves.

Config: "originality" object in gd.config.json next to the log (normally docs/design/gd.config.json; for a
log in <root>/docs/design, <root>/gd.config.json is read when the design dir has none) or --config PATH.
Unknown keys are errors:
  "file": "ORIGINALITY.md"              log file name inside the design dir (a name, not a path)
  "defaults_headings": ["Defaults"]     heading text of the defaults section (exact, any language)
  "moves_headings": ["Moves"]
  "threshold": 0.5                      similarity at or above this counts as a match (0 < t <= 1)
  "window": 8                           a match among the last N moves is a problem; older ones are notes
  "stopwords": []                       extra words to ignore: the game's everywhere-words ("farm",
                                        "enemy") and, for other languages, function words; for kanji
                                        text list single characters or pairs
  "banned_prefixes": ["banned:"]        text prefixes that mark a forbidden default (e.g. ["금지:"])
"""
import argparse
import datetime
import json
import re
import sys
import unicodedata
from pathlib import Path

DEFAULTS = {
    "file": "ORIGINALITY.md",
    "defaults_headings": ["Defaults"],
    "moves_headings": ["Moves"],
    "threshold": 0.5,
    "window": 8,
    "stopwords": [],
    "banned_prefixes": ["banned:"],
}
TEMPLATE = Path(__file__).resolve().parent.parent / "templates" / "ORIGINALITY.md"
STOP_EN = """a an the and or but of to in on at by for with from into onto over under as is are was were be
been being it its this that these those there their they them he she his her we our you your i me my not no
so than then too very can will would should could just only also more most less least some any all each
every one two who whom which what when where why how if else while about after before again out up down off
still yet own even player players game""".split()
STOP_VI = """là và của có cho với trong ngoài trên dưới một những các cái này kia đó thì mà nên rồi được bị
không chưa đã đang sẽ cũng vẫn lại ra vào đi đến từ khi lúc nơi nó họ ta tôi mình người chơi để như rất
quá thêm nữa hay hoặc nhưng vì do nếu""".split()
STOP_KO = """그리고 그러나 하지만 또는 또 및 그 이 저 것 수 등 때 더 매 각 위해 통해 대한 없는 있는 플레이어 게임""".split()
# Korean particles, longest first; stripped from the end of a hangul word (tags too), so 블록을 = 블록
KO_PARTICLES = sorted("""에서는 에게서 으로는 으로도 에서도 에서 에게 한테 으로 까지 부터 처럼 보다 하고 이나 이랑
은 는 이 가 을 를 에 의 도 로 와 과 만 나 랑""".split(), key=len, reverse=True)
RE_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
RE_TAG = re.compile(r"(?<![A-Za-z0-9_/.#:&])#([^\W_][\w-]*)")   # not a link anchor (style.md#palette), URL, &#38;
RE_SEP = re.compile(r"\s+[·・]\s+|\s*\|\s*")          # after NFKC, "｜" is "|"
RE_BULLET = re.compile(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+(.*\S)\s*$")
RE_HEADING = re.compile(r"^##\s+(.+?)\s*[:：]?\s*$")
RE_FENCE = re.compile(r"^\s*(```|~~~)")


class BadInput(Exception):
    pass


# ---------- text normalization ----------

def nfkc(text):
    return unicodedata.normalize("NFKC", text)


def script_of(ch):
    o = ord(ch)
    if 0x3041 <= o <= 0x309F:
        return "hira"
    if 0x30A0 <= o <= 0x30FF or 0x31F0 <= o <= 0x31FF:
        return "kata"
    if 0x3400 <= o <= 0x4DBF or 0x4E00 <= o <= 0x9FFF or 0xF900 <= o <= 0xFAFF or o == 0x3005:
        return "kanji"
    if 0xAC00 <= o <= 0xD7AF:
        return "hangul"
    return "latin"


def kata_to_hira(text):
    return "".join(chr(ord(c) - 0x60) if 0x30A1 <= ord(c) <= 0x30F6 else c for c in text)


def fold_latin(word):
    word = word.replace("đ", "d")
    return "".join(c for c in unicodedata.normalize("NFD", word) if not unicodedata.combining(c))


def fold(text):
    """Comparable form: NFKC, lowercase, Latin without diacritics, katakana as hiragana."""
    out, run, kind = [], [], None
    for ch in nfkc(text).lower():
        k = "latin" if script_of(ch) == "latin" else "cjk"
        if k != kind and run:
            out.append(fold_latin("".join(run)) if kind == "latin" else "".join(run))
            run = []
        run.append(ch)
        kind = k
    if run:
        out.append(fold_latin("".join(run)) if kind == "latin" else "".join(run))
    return kata_to_hira("".join(out))


def norm_latin(w):
    if len(w) > 3 and w.endswith("ies"):
        w = w[:-3] + "y"
    elif len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        w = w[:-1]
    return w[:6]


def segments(word):
    """Split a word into (script, text) runs; katakana keeps its script label after folding."""
    out = []
    for ch in word:
        s = script_of(ch)
        if s == "hira" and ch in "ーゝゞ" and out and out[-1][0] == "kata":
            s = "kata"
        if out and out[-1][0] == s:
            out[-1] = (s, out[-1][1] + ch)
        else:
            out.append((s, ch))
    return out


def strip_particle(word):
    """A hangul word without its trailing particle (블록을 -> 블록); other words unchanged."""
    if word and script_of(word[-1]) == "hangul":
        for p in KO_PARTICLES:
            if word.endswith(p) and len(word) > len(p) and script_of(word[-len(p) - 1]) == "hangul":
                return word[:-len(p)]
    return word


def tokens(text, stop):
    """{normalized token: the text as written} for the words of a text, tags excluded."""
    raw = RE_TAG.sub(" ", nfkc(text).lower())
    out = {}
    for word in re.findall(r"[^\W_]+", raw):
        for script, seg in segments(word):
            if script == "hira":
                continue                                    # particles and endings
            if script == "latin":
                if seg in stop or seg.isdigit() or len(seg) < 2:   # stopwords compared with their diacritics
                    continue
                out.setdefault(norm_latin(fold_latin(seg)), seg)
                continue
            if script == "hangul":                          # Korean is written with spaces: whole words
                stem = strip_particle(seg)
                if stem not in stop and seg not in stop:
                    out.setdefault(stem, seg)
                continue
            folded = kata_to_hira(seg)
            if folded in stop:
                continue
            grams = [folded[i:i + 2] for i in range(len(folded) - 1)] or [folded]
            originals = [seg[i:i + 2] for i in range(len(seg) - 1)] or [seg]
            for g, o in zip(grams, originals):
                if g not in stop:
                    out.setdefault(g, o)
    return out


def tags(text):
    """{folded tag: tag as written}."""
    return {strip_particle(fold(t)): t for t in RE_TAG.findall(nfkc(text))}


# ---------- config and locating the log ----------

def read_text(path):
    data = path.read_bytes()
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise BadInput(f"{path}: not UTF-8 text; save it as UTF-8")


def config_path_for(log_dir):
    """gd.config.json next to the log; for a log in <root>/docs/design, <root>/gd.config.json as a fallback."""
    for d in (log_dir, log_dir.parent.parent if (log_dir.name, log_dir.parent.name) == ("design", "docs") else None):
        if d is not None and (d / "gd.config.json").is_file():
            return d / "gd.config.json"
    return None


def load_config(base_dir, path):
    p = Path(path) if path else config_path_for(base_dir)
    if p is None or not p.is_file():
        if path:
            raise BadInput(f"--config {p}: no such file")
        return dict(DEFAULTS)
    try:
        doc = json.loads(read_text(p))
    except ValueError as e:
        raise BadInput(f"{p}: invalid JSON ({e})")
    if not isinstance(doc, dict):
        raise BadInput(f"{p}: the config must be a JSON object")
    cfg = doc.get("originality", {})
    if not isinstance(cfg, dict):
        raise BadInput(f"{p}: \"originality\" must be an object")
    unknown = sorted(set(cfg) - set(DEFAULTS))
    if unknown:
        raise BadInput(f"{p}: unknown key(s) in \"originality\": {', '.join(unknown)} "
                       f"(known: {', '.join(DEFAULTS)})")
    cfg = {**DEFAULTS, **cfg}
    for key in ("defaults_headings", "moves_headings"):
        v = cfg[key]
        if isinstance(v, str):
            v = [v]
        if not isinstance(v, list) or not v or not all(isinstance(x, str) and x.strip() for x in v):
            raise BadInput(f"{p}: \"{key}\" must be a non-empty list of heading texts")
        cfg[key] = [x.strip() for x in v]
    if {fold(x) for x in cfg["defaults_headings"]} & {fold(x) for x in cfg["moves_headings"]}:
        raise BadInput(f"{p}: defaults_headings and moves_headings must differ")
    f = cfg["file"]
    if not isinstance(f, str) or not f.strip() or re.search(r"[/\\]", f) or f in (".", ".."):
        raise BadInput(f"{p}: \"file\" must be a file name, not a path")
    t = cfg["threshold"]
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not 0 < t <= 1:
        raise BadInput(f"{p}: \"threshold\" must be a number in (0, 1]")
    w = cfg["window"]
    if isinstance(w, bool) or not isinstance(w, int) or w < 1:
        raise BadInput(f"{p}: \"window\" must be a whole number >= 1")
    s = cfg["stopwords"]
    if not isinstance(s, list) or not all(isinstance(x, str) for x in s):
        raise BadInput(f"{p}: \"stopwords\" must be a list of strings")
    b = cfg["banned_prefixes"]
    if isinstance(b, str):
        b = [b]
    if not isinstance(b, list) or not b or not all(isinstance(x, str) and x.strip() for x in b):
        raise BadInput(f"{p}: \"banned_prefixes\" must be a non-empty list of strings")
    cfg["banned_prefixes"] = [x.strip() for x in b]
    return cfg


def resolve(target, config_path, creating=False):
    """(log path, config). The log path may not exist yet when creating."""
    target = Path(target)
    if target.is_file():
        return target, load_config(target.parent, config_path)
    if not target.exists():
        if creating and target.suffix.lower() == ".md":
            if not target.parent.is_dir():
                raise FileNotFoundError(f"{target.parent}: the folder for the new log does not exist")
            return target, load_config(target.parent, config_path)
        if creating and target.suffix:
            raise BadInput(f"{target}: a new log must be a .md file")
        raise FileNotFoundError(f"{target}: no such file or directory")
    for d in (target, target / "docs" / "design"):
        cfg = load_config(d, config_path)
        if (d / cfg["file"]).is_file():
            return d / cfg["file"], cfg
    if creating:
        d = target / "docs" / "design" if (target / "docs" / "design").is_dir() else target
        cfg = load_config(d, config_path)
        return d / cfg["file"], cfg
    raise FileNotFoundError(f"no {DEFAULTS['file']} (or the configured file) in {target} or "
                            f"{target / 'docs' / 'design'}; run: moves_log.py \"{target}\" init")


def heading_of(line):
    m = RE_HEADING.match(line)
    return fold(m.group(1)) if m else None


def section_of(heading, cfg):
    if heading is None:
        return None
    if heading in {fold(n) for n in cfg["defaults_headings"]}:
        return "defaults"
    if heading in {fold(n) for n in cfg["moves_headings"]}:
        return "moves"
    return "other"


def live(lines):
    """Indexes of the lines outside HTML comments and code fences (examples there are not entries)."""
    out, in_comment, fence = [], False, None
    for i, line in enumerate(lines):
        if in_comment:
            in_comment = "-->" not in line
            continue
        f = RE_FENCE.match(line)
        if fence:
            if f and f.group(1) == fence:
                fence = None
            continue
        if f:
            fence = f.group(1)
            continue
        if "<!--" in line:
            in_comment = "-->" not in line.split("<!--", 1)[1]
            if in_comment or not line.split("<!--", 1)[0].strip():
                continue
        out.append(i)
    return out


def parse(path, cfg):
    """Entries with line numbers; malformed bullets go to 'skipped', unknown headings to 'other_headings'.
    Moves come back oldest first by date (file order breaks ties), so hand-placed lines keep the window right."""
    lines = read_text(path).splitlines()
    out = {"defaults": [], "moves": [], "skipped": [], "other_headings": [], "found": set(), "headings": []}
    section = None
    hint = "fields are separated by ' · ', ' | ', '｜' or ' ・ '"
    for i in live(lines):
        no, line = i + 1, lines[i]
        h = heading_of(line)
        if h is not None:
            section = section_of(h, cfg)
            if section == "other":
                out["other_headings"].append({"line": no, "text": line.strip()})
            else:
                out["found"].add(section)
                out["headings"].append((section, no))
            continue
        m = RE_BULLET.match(line)
        if section not in ("defaults", "moves") or not m:
            continue
        fields = [f.strip() for f in RE_SEP.split(nfkc(m.group(1)))]
        if section == "moves":
            if len(fields) < 3 or not RE_DATE.match(fields[0]) or not real_date(fields[0]):
                out["skipped"].append({"line": no, "text": line.strip(),
                                       "why": f"a move needs: YYYY-MM-DD (a real date) · kind · move [· where]; {hint}"})
                continue
            entry = {"date": fields[0], "kind": fields[1], "text": fields[2], "where": " · ".join(fields[3:])}
        else:
            if len(fields) < 2:
                out["skipped"].append({"line": no, "text": line.strip(),
                                       "why": f"a default needs: kind · text; {hint}"})
                continue
            entry = {"kind": fields[0], "text": " · ".join(fields[1:])}
        entry["line"] = no
        out[section].append(entry)
    out["moves"].sort(key=lambda m: m["date"])                # stable: file order within one date
    if not out["found"]:
        found = ", ".join(h["text"] for h in out["other_headings"]) or "none"
        raise BadInput(f"{path}: not an originality log: no '## {cfg['defaults_headings'][0]}' or "
                       f"'## {cfg['moves_headings'][0]}' heading (headings found: {found}). Translated "
                       f"headings go in gd.config.json \"originality\" next to the log or in --config.")
    return out


def structure_warnings(log, cfg):
    w = []
    for key in ("defaults", "moves"):
        if key not in log["found"]:
            w.append(f"no '## {cfg[key + '_headings'][0]}' heading: that section is treated as empty")
    if len(log["found"]) < 2 and log["other_headings"]:
        w.append("headings not recognized: " + ", ".join(f"line {h['line']} {h['text']}" for h in log["other_headings"]))
    for key in ("defaults", "moves"):
        at = [no for s, no in log["headings"] if s == key]
        if len(at) > 1:
            w.append(f"'## {cfg[key + '_headings'][0]}' appears {len(at)} times (lines "
                     f"{', '.join(map(str, at))}): merge them; new entries go to the last one")
    for s in log["skipped"]:
        w.append(f"line {s['line']}: skipped malformed entry ({s['why']}): {s['text']}")
    return w


def real_date(text):
    try:
        datetime.date.fromisoformat(text)
        return True
    except ValueError:
        return False


# ---------- similarity ----------

def stopset(cfg):
    """Lowercased, NFKC, katakana as hiragana; diacritics kept, so Vietnamese "mà" never hides "ma"."""
    return {kata_to_hira(nfkc(s).lower().strip()) for s in STOP_EN + STOP_VI + STOP_KO + list(cfg["stopwords"])}


def overlap(a, b):
    return len(a & b) / min(len(a), len(b)) if a and b else 0.0


def similarity(a, b, stop):
    """(tag score, word score, why) between two entry texts."""
    ta, tb = tags(a), tags(b)
    wa, wb = tokens(a, stop), tokens(b, stop)
    shared_w = wa.keys() & wb.keys()
    t = overlap(ta.keys(), tb.keys())
    need = 2 if min(len(wa), len(wb)) <= 3 else 3
    w = len(shared_w) / min(len(wa), len(wb)) if len(shared_w) >= need else 0.0
    if t >= w and t > 0:
        why = "shared tags: " + ", ".join(sorted("#" + ta[k] for k in ta.keys() & tb.keys()))
    else:
        why = "shared words: " + ", ".join(sorted(wa[k] for k in shared_w))
    return t, w, why


def is_banned(text, cfg):
    t = fold(text).strip()
    return any(t.startswith(fold(p)) for p in cfg["banned_prefixes"])


def check(log, move, kind, cfg):
    """Problems (defaults, recent moves) and notes for a candidate move."""
    stop = stopset(cfg)
    if not tags(move) and len(tokens(move, stop)) < 2:
        raise BadInput("the move is too short to compare: describe it in a few words and add #tags")
    thr = float(cfg["threshold"])
    problems, notes = [], []
    for d in log["defaults"]:
        t, w, why = similarity(move, d["text"], stop)
        score = max(t, w)
        if score >= thr:
            banned = is_banned(d["text"], cfg)
            problems.append({"type": "banned" if banned else "default", "line": d["line"],
                             "entry": f"{d['kind']} · {d['text']}", "score": round(score, 2), "why": why})
    moves = log["moves"]
    recent_from = max(0, len(moves) - int(cfg["window"]))
    for i, mv in enumerate(moves):
        t, w, why = similarity(move, mv["text"], stop)
        score = max(t, w)
        if score < thr:
            continue
        other_layer = kind and mv["kind"] and fold(mv["kind"]) != fold(kind) and w < thr
        recent = i >= recent_from
        item = {"type": "repeat" if recent and not other_layer else
                "other layer" if other_layer else "old repeat", "line": mv["line"],
                "entry": f"{mv['date']} · {mv['kind']} · {mv['text']}", "score": round(score, 2), "why": why}
        (problems if item["type"] == "repeat" else notes).append(item)
    known = set()
    for e in log["defaults"] + moves:
        known |= tags(e["text"]).keys()
    new = [t for k, t in tags(move).items() if k not in known]
    if new and known:
        notes.append({"type": "new tags", "line": 0, "entry": "", "score": 0.0,
                      "why": "not in the log yet: " + ", ".join("#" + t for t in new) +
                             " (check list --only tags for an existing tag that fits)"})
    recent = moves[recent_from:]
    if len(recent) >= 4:
        if kind:
            n = sum(1 for m in recent if fold(m["kind"]) == fold(kind))
            if n * 2 > len(recent):
                notes.append({"type": "kind streak", "line": 0, "entry": kind, "score": round(n / len(recent), 2),
                              "why": f"{n} of the last {len(recent)} moves are '{kind}': the off-default work "
                                     f"keeps landing on one layer"})
        cand = set(tags(move)) | set(tokens(move, stop))
        counts = {}
        for m in recent:
            for k, v in {**{t: "#" + o for t, o in tags(m["text"]).items()}, **tokens(m["text"], stop)}.items():
                counts.setdefault(k, [0, v])[0] += 1
        for k, (n, shown) in sorted(counts.items(), key=lambda x: -x[1][0]):
            if n * 2 > len(recent) and k in cand:
                notes.append({"type": "theme streak", "line": 0, "entry": shown, "score": round(n / len(recent), 2),
                              "why": f"'{shown}' is in {n} of the last {len(recent)} moves and in this one: "
                                     f"a theme carrying every answer is a habit"})
                break
    key = lambda x: -x["score"]
    return sorted(problems, key=key), sorted(notes, key=key)


# ---------- writing ----------

def clean_field(value, name):
    value = " ".join(str(value).split())
    if not value:
        raise BadInput(f"--{name} is empty")
    if re.search(r"[·|｜]|\s・\s", value):
        raise BadInput(f"--{name} must not contain '·', '|', '｜' or ' ・ ' (they separate fields): {value!r}")
    return value


def newline_of(text):
    return "\r\n" if "\r\n" in text else "\n"


def write_lines(path, lines, nl, bom=False):
    path.write_bytes((b"\xef\xbb\xbf" if bom else b"") + (nl.join(lines).rstrip("\r\n") + nl).encode("utf-8"))


def has_bom(path):
    return path.read_bytes().startswith(b"\xef\xbb\xbf")


def insert_bullet(path, cfg, section_key, bullet):
    """Append a bullet at the end of the (last) section, creating the section if the file lacks it.
    Headings inside comments and code fences do not count."""
    text = read_text(path)
    nl, lines = newline_of(text), text.splitlines()
    live_heads = [i for i in live(lines) if heading_of(lines[i]) is not None]
    names = {fold(n) for n in cfg[section_key + "_headings"]}
    starts = [i for i in live_heads if heading_of(lines[i]) in names]
    if not starts:
        new = ["", f"## {cfg[section_key + '_headings'][0]}", "", bullet]
        other = {fold(n) for n in cfg["moves_headings"]}
        before = next((i for i in live_heads if heading_of(lines[i]) in other), None)
        if section_key == "defaults" and before is not None:
            lines[before:before] = new[1:] + [""]
        else:
            lines += new
    else:
        start = starts[-1]
        end = next((i for i in live_heads if i > start), len(lines))
        last = end
        while last > start + 1 and not lines[last - 1].strip():
            last -= 1
        lines.insert(last, bullet)
    write_lines(path, lines, nl, has_bom(path))


def init(path, cfg):
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    text = read_text(TEMPLATE).replace("\r\n", "\n")
    text = text.replace("\n## Defaults\n", f"\n## {cfg['defaults_headings'][0]}\n")
    text = text.replace("\n## Moves\n", f"\n## {cfg['moves_headings'][0]}\n")
    path.write_bytes(text.encode("utf-8"))
    return True


def remove(path, cfg, line_no, match=None):
    log = parse(path, cfg)
    entry = next((e for e in log["defaults"] + log["moves"] if e["line"] == line_no), None)
    if entry is None:
        raise BadInput(f"line {line_no} is not an entry of the log (use the line numbers from list or check)")
    text = read_text(path)
    lines = text.splitlines()
    if match is not None and fold(" ".join(match.split())) not in fold(" ".join(lines[line_no - 1].split())):
        raise BadInput(f"line {line_no} does not contain {match!r} (line numbers shift after add/default/remove; "
                       f"run list again): {lines[line_no - 1].strip()}")
    removed = lines.pop(line_no - 1)
    write_lines(path, lines, newline_of(text), has_bom(path))
    return removed.strip()


# ---------- output ----------

def show_items(items):
    return [f"  {it['type']:<12} {it['score']:.2f}  line {it['line']}: {it['entry']}  ({it['why']})"
            if it["line"] else f"  {it['type']:<12} {it['why']}" for it in items]


def run(a):
    report = {"tool": "moves_log", "command": a.cmd}
    lines, code = [], 0
    path, cfg = resolve(a.target, a.config, creating=a.cmd in ("init", "add", "default"))
    report["file"] = str(path)
    if a.cmd == "init":
        created = init(path, cfg)
        report["created"] = created
        lines.append(f"{'created' if created else 'already exists'}: {path}")
        return report, lines, 0
    if a.cmd in ("add", "default"):
        kind, move = clean_field(a.kind, "kind"), clean_field(a.move, "move")
        stop = stopset(cfg)
        if not tags(move) and len(tokens(move, stop)) < 2:
            raise BadInput("the entry is too short to match later: describe it in a few words and add #tags")
        if a.cmd == "add":
            if not RE_DATE.match(a.date) or not real_date(a.date):   # 3.11+ also takes 20260101; 3.10 does not
                raise BadInput(f"--date must be a real date YYYY-MM-DD, got {a.date!r}")
            where = " ".join(a.where.split())
            if where:
                clean_field(where, "where")
        created = init(path, cfg)
        log = parse(path, cfg)
        if a.cmd == "add":
            problems, notes = check(log, move, kind, cfg)
            bullet = f"- {a.date} · {kind} · {move}" + (f" · {where}" if where else "")
            banned = [p for p in problems if p["type"] == "banned"]
            if banned:
                report.update(added=None, problems=problems, notes=notes)
                lines.append("not added: the move matches a thing the project forbids:")
                lines += show_items(banned)
                lines.append("if the rule itself changed, remove that default (remove --line N) and add again.")
                return report, lines, 1
            insert_bullet(path, cfg, "moves", bullet)
            report.update(added=bullet, problems=problems, notes=notes)
            lines.append(f"added to {path.name}: {bullet}")
            similar = [x for x in problems + notes if x["line"]]
            if similar:
                lines.append("note: this move resembles earlier entries (recorded anyway: the user decided):")
                lines += show_items(similar)
            other = [x for x in notes if not x["line"]]
            if other:
                lines += show_items(other)
        else:
            bullet = f"- {kind} · {move}"
            insert_bullet(path, cfg, "defaults", bullet)
            report["added"] = bullet
            lines.append(f"added default to {path.name}: {bullet}")
        if created:
            lines.insert(0, f"created {path}")
        report["created"] = created
        return report, lines, 0
    if a.cmd == "remove":
        removed = remove(path, cfg, a.line, a.match)
        report["removed"] = removed
        return report, [f"removed line {a.line}: {removed}"], 0

    log = parse(path, cfg)
    warnings = structure_warnings(log, cfg)
    report["warnings"] = warnings
    lines += [f"warning: {w}" for w in warnings]
    if a.cmd == "list":
        match = lambda e: not a.kind or fold(e["kind"]) == fold(a.kind)
        defaults = [d for d in log["defaults"] if match(d)]
        moves = [m for m in log["moves"] if match(m)]
        moves = moves[-a.last:] if a.last > 0 else moves
        tag_count, kinds = {}, {}
        for e in log["defaults"] + log["moves"]:
            for k, t in tags(e["text"]).items():
                tag_count.setdefault(k, [0, t])[0] += 1
        for m in log["moves"]:
            kinds[m["kind"]] = kinds.get(m["kind"], 0) + 1
        report.update(defaults=defaults, moves=moves, kinds=kinds,
                      tags={t: n for n, t in sorted(tag_count.values(), key=lambda x: (-x[0], x[1]))})
        show = a.only or "all"
        if show in ("all", "defaults"):
            lines.append(f"Defaults ({len(defaults)}):")
            lines += [f"  {d['line']:>4}  {d['kind']} · {d['text']}" for d in defaults] or \
                     ["  (none yet: list the genre and setting defaults first)"]
        if show in ("all", "moves"):
            lines.append(f"Recent moves ({len(moves)} of {len(log['moves'])}), newest first:")
            lines += [f"  {m['line']:>4}  {m['date']} · {m['kind']} · {m['text']}" +
                      (f" · {m['where']}" if m["where"] else "") for m in reversed(moves)] or ["  (none yet)"]
            if kinds:
                lines.append("Moves per kind: " + ", ".join(f"{k} {n}" for k, n in
                                                           sorted(kinds.items(), key=lambda x: (-x[1], x[0]))))
        if show in ("all", "tags"):
            lines.append("Tags (reuse these): " + (", ".join(f"#{t} {n}" if n > 1 else f"#{t}" for t, n in
                                                            report["tags"].items()) or "(none yet)"))
        return report, lines, 0

    problems, notes = check(log, a.move, a.kind, cfg)
    report.update(problems=problems, notes=notes)
    if problems:
        lines.append(f"{len(problems)} problem(s): the candidate looks like a listed default or a recent move.")
        lines += show_items(problems)
        if any(p["type"] == "banned" for p in problems):
            lines.append("banned: the project's rules forbid this; do not keep it (add refuses it).")
        lines.append("fix: move away for a reason taken from this game, or keep it and write the reason "
                     "in DECISIONS.md.")
    if notes:
        lines.append(f"{len(notes)} note(s):")
        lines += show_items(notes)
    if not problems:
        lines.append(f"no match with the listed defaults or recent moves ({len(log['defaults'])} defaults, "
                     f"{len(log['moves'])} moves checked). A pass only means the log does not list it.")
        if not log["defaults"]:
            lines.append("note: the Defaults section is empty, so nothing was checked against the genre; fill it first.")
    code = 1 if problems or (a.strict and (notes or warnings)) else 0
    return report, lines, code


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("target", help="game root, design dir, or the log file")
    ap.add_argument("--config", help="path to gd.config.json (default: next to the log)")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="notes and warnings also fail")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("init")
    p = sub.add_parser("list")
    p.add_argument("--kind")
    p.add_argument("--last", type=int, default=12, help="moves to show (0 = all)")
    p.add_argument("--only", choices=["defaults", "moves", "tags"])
    p = sub.add_parser("check")
    p.add_argument("--move", required=True)
    p.add_argument("--kind")
    p = sub.add_parser("add")
    p.add_argument("--kind", required=True)
    p.add_argument("--move", required=True)
    p.add_argument("--where", default="")
    p.add_argument("--date", default=datetime.date.today().isoformat())
    p = sub.add_parser("default")
    p.add_argument("--kind", required=True)
    p.add_argument("--move", required=True)
    p = sub.add_parser("remove")
    p.add_argument("--line", type=int, required=True)
    p.add_argument("--match", help="text the line must contain (guards against shifted line numbers)")
    for sp in sub.choices.values():          # accept the global flags after the command too
        sp.add_argument("--json", action="store_true", default=argparse.SUPPRESS)
        sp.add_argument("--strict", action="store_true", default=argparse.SUPPRESS)
        sp.add_argument("--config", default=argparse.SUPPRESS)
    a = ap.parse_args()
    try:
        report, lines, code = run(a)
    except (FileNotFoundError, BadInput) as e:
        report, lines, code = {"tool": "moves_log", "command": a.cmd, "error": str(e)}, [f"error: {e}"], 2
    except Exception as e:                    # never let a crash look like "problems found" (exit 1)
        report = {"tool": "moves_log", "command": a.cmd, "error": f"internal error: {e!r}"}
        lines, code = [f"internal error: {e!r} (please report it)"], 2
    print(json.dumps(report, ensure_ascii=False, indent=1) if a.json else "\n".join(lines))
    sys.exit(code)


if __name__ == "__main__":
    main()
