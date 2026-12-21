#!/usr/bin/env python3
"""FETCH phase of gd-pose-ref: download queued reference images into a folder, without any image going
through the agent's context. Prints one summary line.

  python -I fetch_refs.py QUEUE.json --add BATCH.json|-  [--topic NAME]
  python -I fetch_refs.py QUEUE.json [--out DIR] [--max 30] [--delay 2] [--dry-run]
                          [--timeout 20] [--max-mb 15] [--allow-git] [--json] [--strict]

QUEUE.json gathers the pins found by scripts/collect_pins.js, one batch per search query:
  {"topic": "spear-two-hand-guard",
   "batches": [{"query": "spear guard side view", "page": "https://...", "collected": "YYYY-MM-DD",
                "pins": [{"pin": "https://www.pinterest.com/pin/123/", "img": "https://i.pinimg.com/736x/..",
                          "alt": "..."}]}]}
A single batch object (with "pins") is also accepted as a queue.

--add SRC        merge one batch (a file, or - for stdin) into QUEUE.json, creating it; pins already
                 queued (same pin or image URL) are left out. Downloads nothing. A batch with no pins or
                 "wall": true exits 1: a sign-in wall or captcha, ask the user.
--topic NAME     topic for a new queue (default: the queue's folder name).

Fetch mode downloads up to --max new images (default 30, at most 100) in queue order into --out
(default: <queue folder>/raw), named <topic>_001.jpg, <topic>_002.png ... after the highest number there,
and records each one in <out>/sources.json (the skill's templates/sources.json shape, read by
contact_sheet.py): file, url (the pin page), image_url, query, alt, fetched date, size, bytes, sha256.
A pin whose pin or image URL is already in sources.json is skipped without a request; an image whose
bytes are already there (sha256) is not saved twice, and its URL goes to "duplicates" so it is not asked
again. Failed pins stay in the queue and are tried on the next run. When a URL has a size segment (/736x/) and fails,
/originals/ then /474x/ are tried. --delay seconds pass between network requests (at least 1).
Run --dry-run first and show its line to the user: downloads need the user's go-ahead for each run.

Keep the folder outside the game repo: a folder inside a git work tree exits 2 unless --allow-git (only
for a folder the repo ignores). References are for the eye only: never into an image or video model.

Checks (problem = exit 1; note = exit 1 only with --strict):
- failed (problem): a pin could not be downloaded, or the answer was not an image or too big.
- rate-limited (problem): the site answered 429, or three downloads in a row failed; the run stopped.
  Wait (hours, not seconds) before the next run.
- small (note): a saved image's shorter side is under 300 px.
Exit 2: the queue is missing or not valid, the output folder sits inside a git repo, a bad option.

--json prints one object: {"tool": "fetch_refs", "mode", "queue", "out", "queued", "new", "fetched": [{"file",
"url", "size", "bytes"}], "skipped": {"known", "duplicate"}, "left", "bytes", "problems", "notes"}.
"""
import argparse
import datetime
import hashlib
import json
import re
import struct
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

MAX_CAP = 100
MIN_DELAY = 1.0
SMALL = 300
EST_BYTES = 120_000          # typical 736x JPEG, for the dry-run estimate
SIZE_SEG = re.compile(r"/(\d+x\d*|originals)/")
USER_AGENT = "Mozilla/5.0 (compatible; pose-reference-fetch/1.0)"


class BadInput(Exception):
    pass


class RateLimited(Exception):
    pass


# ---------------------------------------------------------------- image sniffing (stdlib only)
def sniff(data: bytes):
    """(extension, (w, h) or None) for PNG, JPEG, GIF, WebP; None when the bytes are not an image."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) >= 24:
        return ".png", struct.unpack(">II", data[16:24])
    if data[:6] in (b"GIF87a", b"GIF89a") and len(data) >= 10:
        return ".gif", struct.unpack("<HH", data[6:10])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8 " and len(data) >= 30:
            w, h = struct.unpack("<HH", data[26:30])
            return ".webp", (w & 0x3FFF, h & 0x3FFF)
        if kind == b"VP8L" and len(data) >= 25:
            b = data[21:25]
            return ".webp", (1 + (((b[1] & 0x3F) << 8) | b[0]), 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | (b[1] >> 6)))
        if kind == b"VP8X" and len(data) >= 30:
            return ".webp", (1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little"))
        return ".webp", None
    if data[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7 or marker == 0xFF:
                i += 1 if marker == 0xFF else 2
                continue
            length = struct.unpack(">H", data[i + 2:i + 4])[0]
            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return ".jpg", (w, h)
            i += 2 + length
        return ".jpg", None
    return None


# ---------------------------------------------------------------- queue
def load_json(path: Path, what):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except OSError as e:
        raise BadInput(f"{path}: cannot read {what} ({e})")
    except ValueError as e:
        raise BadInput(f"{path}: {what} is not valid JSON ({e})")


def batches_of(data, path):
    if isinstance(data, dict) and isinstance(data.get("batches"), list):
        batches = data["batches"]
    elif isinstance(data, dict) and isinstance(data.get("pins"), list):
        batches = [data]
    else:
        raise BadInput(f"{path}: no \"batches\" list and no \"pins\" list (see the docstring for the shape)")
    for b in batches:
        if not isinstance(b, dict) or not isinstance(b.get("pins"), list):
            raise BadInput(f"{path}: a batch without a \"pins\" list")
        for p in b["pins"]:
            if not isinstance(p, dict) or not isinstance(p.get("img"), str) or "://" not in p["img"]:
                raise BadInput(f"{path}: a pin without an \"img\" URL: {str(p)[:80]}")
    return batches


def add_batch(queue: Path, src, topic):
    if src == "-":
        try:
            batch = json.loads(sys.stdin.read())
        except ValueError as e:
            raise BadInput(f"stdin: batch is not valid JSON ({e})")
    else:
        batch = load_json(Path(src), "batch")
    if isinstance(batch, str):                # the JS tool may hand back the JSON string itself, quoted
        try:
            batch = json.loads(batch)
        except ValueError as e:
            raise BadInput(f"{src}: batch is a string, not JSON ({e})")
    new_batches = batches_of(batch, src)
    if queue.exists():
        data = load_json(queue, "queue")
        batches_of(data, queue)
        if "batches" not in data:
            data = {"topic": topic or queue.parent.name, "batches": [data]}
    else:
        if not queue.parent.is_dir():
            raise BadInput(f"{queue.parent}: folder does not exist")
        data = {"topic": topic or queue.parent.name, "batches": []}
    seen = {k for b in data["batches"] for p in b["pins"] for k in (p.get("pin"), p["img"]) if k}
    added = dup = 0
    walls = []
    for b in new_batches:
        keep = []
        for p in b["pins"]:
            if p.get("pin") in seen or p["img"] in seen:
                dup += 1
                continue
            seen.update(k for k in (p.get("pin"), p["img"]) if k)
            keep.append(p)
        added += len(keep)
        if b.get("wall") or not b["pins"]:
            walls.append(b.get("query") or "?")
        data["batches"].append({**b, "pins": keep})
    queue.write_bytes((json.dumps(data, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
    total = sum(len(b["pins"]) for b in data["batches"])
    problems = [{"kind": "no-pins", "path": str(queue),
                 "msg": f"query '{q}': no pins (sign-in wall, captcha or empty page); ask the user, never sign in"}
                for q in walls]
    return {"tool": "fetch_refs", "mode": "add", "queue": str(queue), "added": added, "already": dup,
            "queued": total, "queries": len(data["batches"]), "problems": problems, "notes": []}


# ---------------------------------------------------------------- fetch
def inside_git(folder: Path):
    for p in [folder, *folder.parents]:
        if (p / ".git").exists():
            return p
    return None


def variants(url):
    out = [url]
    if SIZE_SEG.search(url):
        for seg in ("/originals/", "/474x/"):
            v = SIZE_SEG.sub(seg, url, count=1)
            if v not in out:
                out.append(v)
    return out


def download(url, timeout, max_bytes):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            data = r.read(max_bytes + 1)
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise RateLimited(f"{url}: HTTP 429 (too many requests)")
        return None, f"HTTP {e.code}"
    except (urllib.error.URLError, OSError, ValueError) as e:
        return None, f"{getattr(e, 'reason', e)}"
    if len(data) > max_bytes:
        return None, f"larger than {max_bytes // 1_000_000} MB"
    return data, None


def slug(text):
    s = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return s[:40] or "ref"


def fetch(args):
    queue = Path(args.queue)
    if not queue.is_file():
        raise BadInput(f"{queue}: no such queue file (collect pins first, then --add)")
    data = load_json(queue, "queue")
    batches = batches_of(data, queue)
    topic = (data.get("topic") if isinstance(data, dict) else None) or queue.parent.name
    if not 1 <= args.max <= MAX_CAP:
        raise BadInput(f"--max must be 1-{MAX_CAP} (small batches, the user agrees to each)")
    out = Path(args.out) if args.out else queue.parent / "raw"
    git = inside_git(next(p for p in [out.resolve(), *out.resolve().parents] if p.exists()))
    if git and not args.allow_git:
        raise BadInput(f"{out}: inside the git repo at {git}; keep references outside the game repo "
                       "(--allow-git only for a folder the repo ignores)")
    src_path = out / "sources.json"
    sources = load_json(src_path, "sources") if src_path.exists() else {"topic": topic, "searched": [], "images": []}
    if not isinstance(sources.get("images"), list):
        raise BadInput(f"{src_path}: no \"images\" list")
    known = {k for e in sources["images"] for k in (e.get("url"), e.get("image_url")) if k}
    known |= {e.get("image_url") for e in sources.get("duplicates", []) if isinstance(e, dict)}
    hashes = {e.get("sha256") for e in sources["images"] if e.get("sha256")}
    pending, skipped_known = [], 0
    for b in batches:
        for p in b["pins"]:
            if p.get("pin") in known or p["img"] in known:
                skipped_known += 1
            elif all(p["img"] != q["img"] for q, _ in pending):
                pending.append((p, b.get("query", "")))
    take, left = pending[:args.max], max(0, len(pending) - args.max)
    rep = {"tool": "fetch_refs", "mode": "dry-run" if args.dry_run else "fetch", "queue": str(queue),
           "out": str(out), "queued": sum(len(b["pins"]) for b in batches), "new": len(pending),
           "fetched": [], "skipped": {"known": skipped_known, "duplicate": 0}, "left": left, "bytes": 0,
           "hosts": sorted({urllib.parse.urlparse(p["img"]).netloc or "file" for p, _ in take}),
           "problems": [], "notes": []}
    if args.dry_run or not take:
        rep["estimate_bytes"] = len(take) * EST_BYTES
        rep["would_fetch"] = len(take)
        return rep
    out.mkdir(parents=True, exist_ok=True)
    prefix = slug(topic)
    nums = [int(m.group(1)) for f in out.iterdir() if (m := re.match(re.escape(prefix) + r"_(\d+)\.", f.name))]
    nxt = max(nums, default=0) + 1
    today = datetime.date.today().isoformat()
    for q in sorted({q for _, q in take if q} - set(sources.get("searched", []))):
        sources.setdefault("searched", []).append(q)
    fails_in_row, last_net = 0, None
    for k, (pin, query) in enumerate(take):
        data_b, err = None, None
        try:
            for url in variants(pin["img"]):
                if url.startswith(("http://", "https://")):
                    if last_net is not None:
                        wait = max(args.delay, MIN_DELAY) - (time.monotonic() - last_net)
                        if wait > 0:
                            time.sleep(wait)
                    last_net = time.monotonic()
                data_b, err = download(url, args.timeout, int(args.max_mb * 1_000_000))
                if data_b is not None:
                    break
        except RateLimited as e:
            rep["problems"].append({"kind": "rate-limited", "path": pin["img"],
                                    "msg": f"{e}; stopped the run, wait hours before the next one"})
            rep["left"] += len(take) - k
            break
        kind = sniff(data_b) if data_b is not None else None
        if data_b is not None and kind is None:
            err = "not an image"
        if err:
            rep["problems"].append({"kind": "failed", "path": pin["img"], "msg": f"{pin.get('pin') or pin['img']}: {err}"})
            fails_in_row += 1
            if fails_in_row >= 3:
                rep["problems"].append({"kind": "rate-limited", "path": pin["img"],
                                        "msg": "three downloads in a row failed; stopped the run (blocked or offline?)"})
                rep["left"] += len(take) - k - 1
                break
            continue
        fails_in_row = 0
        digest = hashlib.sha256(data_b).hexdigest()
        if digest in hashes:
            rep["skipped"]["duplicate"] += 1
            sources.setdefault("duplicates", []).append({"image_url": pin["img"], "sha256": digest})
            out.mkdir(parents=True, exist_ok=True)
            src_path.write_bytes((json.dumps(sources, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
            continue
        ext, size = kind
        name = f"{prefix}_{nxt:03d}{ext}"
        nxt += 1
        (out / name).write_bytes(data_b)
        hashes.add(digest)
        entry = {"file": name, "url": pin.get("pin") or pin["img"], "image_url": pin["img"], "query": query,
                 "alt": pin.get("alt", ""), "by": "", "fetched": today,
                 "size": list(size) if size else None, "bytes": len(data_b), "sha256": digest,
                 "note": "study only, never an input to an image or video model"}
        sources["images"].append(entry)
        src_path.write_bytes((json.dumps(sources, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        rep["fetched"].append({"file": name, "url": entry["url"], "size": entry["size"], "bytes": len(data_b)})
        rep["bytes"] += len(data_b)
        if size and min(size) < SMALL:
            rep["notes"].append({"kind": "small", "path": str(out / name),
                                 "msg": f"{name}: {size[0]}x{size[1]} px, shorter side under {SMALL}"})
    return rep


def summary(rep):
    if rep["mode"] == "add":
        line = (f"{rep['queue']}: +{rep['added']} pins ({rep['already']} already queued), "
                f"{rep['queued']} queued over {rep['queries']} queries")
    elif rep["mode"] == "fetch" and "would_fetch" in rep:
        line = f"nothing new to fetch: {rep['skipped']['known']} of {rep['queued']} queued pins already in {rep['out']}"
    elif rep["mode"] == "dry-run":
        line = (f"would fetch {rep['would_fetch']} of {rep['new']} new pins ({rep['left']} left for a later run, "
                f"{rep['skipped']['known']} already fetched) from {', '.join(rep['hosts']) or '-'} into "
                f"{rep['out']}, about {rep['estimate_bytes'] / 1e6:.1f} MB")
    else:
        fails = sum(p["kind"] == "failed" for p in rep["problems"])
        line = (f"fetched {len(rep['fetched'])} ({rep['bytes'] / 1e6:.1f} MB) into {rep['out']}, skipped "
                f"{rep['skipped']['known']} known + {rep['skipped']['duplicate']} duplicate, failed {fails}, "
                f"{rep['left']} left in the queue")
        if any(p["kind"] == "rate-limited" for p in rep["problems"]):
            line += "; STOPPED (rate-limited or blocked), wait before the next run"
        if rep["notes"]:
            line += f"; {len(rep['notes'])} small"
    if rep["problems"]:
        line += " (details: --json)"
    return line


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Download queued pose references, one summary line.")
    ap.add_argument("queue")
    ap.add_argument("--add")
    ap.add_argument("--topic")
    ap.add_argument("--out")
    ap.add_argument("--max", type=int, default=30)
    ap.add_argument("--delay", type=float, default=2.0)
    ap.add_argument("--timeout", type=float, default=20.0)
    ap.add_argument("--max-mb", type=float, default=15.0)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--allow-git", action="store_true")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    try:
        rep = add_batch(Path(args.queue), args.add, args.topic) if args.add else fetch(args)
    except BadInput as e:
        if args.json:
            print(json.dumps({"tool": "fetch_refs", "error": str(e)}, ensure_ascii=False))
        else:
            print(f"error: {e}")
        sys.exit(2)
    print(json.dumps(rep, ensure_ascii=False, indent=1) if args.json else summary(rep))
    bad = rep["problems"] or (args.strict and rep["notes"])
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
