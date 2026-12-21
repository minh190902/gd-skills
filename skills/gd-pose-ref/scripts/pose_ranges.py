#!/usr/bin/env python3
"""Turn per-image pose notes into value ranges (min / median / max) for a pose config and a checker.

  python -I pose_ranges.py NOTES.json [--view side,three_quarter] [--json] [--strict]

NOTES.json follows the skill's templates/pose_notes.json:
  {"topic": "spear two-hand guard", "facing": "right",
   "poses": [{"image": 3, "file": "spear_03.jpg", "view": "three_quarter", "use": true,
              "measures": {"grip_gap_sw": 1.2, "rear_hand_at": "hip", "shaft_deg": 15},
              "note": "rear hand at the hip near the butt, front arm reaching"}]}

Poses with "use": false are counted but left out of every range. --view keeps only poses whose "view"
is in the list (the game's camera angle and its neighbours). Numeric measures give n, min, median, max
and the image numbers they came from; text measures (where a hand sits, which leg leads) give counts.
The measures and their units are defined in the skill's references/reading-poses.md; the known keys:
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

# key: (unit, low, high) - a value outside [low, high] is almost always a unit mix-up
NUMERIC = {
    "grip_gap_sw": ("shoulder widths", 0.0, 4.0),
    "grip_gap_h": ("body heights", 0.0, 1.5),
    "rear_hand_h": ("body heights above ground", 0.0, 1.4),
    "front_hand_h": ("body heights above ground", 0.0, 1.4),
    "front_hand_reach_sw": ("shoulder widths ahead of the chest", -2.0, 4.0),
    "shaft_deg": ("degrees above horizontal", -90.0, 90.0),
    "torso_turn_deg": ("degrees (0 = chest square to the target)", -45.0, 135.0),
    "back_lean_deg": ("degrees from vertical, forward +", -60.0, 90.0),
    "front_knee_deg": ("degrees of bend (0 = straight)", 0.0, 160.0),
    "rear_knee_deg": ("degrees of bend (0 = straight)", 0.0, 160.0),
    "front_elbow_deg": ("degrees of bend (0 = straight)", 0.0, 170.0),
    "rear_elbow_deg": ("degrees of bend (0 = straight)", 0.0, 170.0),
    "stride_h": ("body heights, ankle to ankle", 0.0, 1.6),
}
CATEGORICAL = {
    "rear_hand_at": {"hip", "waist", "chest", "shoulder", "head", "behind"},
    "front_hand_at": {"hip", "waist", "chest", "shoulder", "head", "extended"},
    "grip": {"two_hand", "one_hand", "braced", "none"},
    "lead_leg": {"same_side_as_front_hand", "opposite", "square"},
}
VIEWS = {"side", "three_quarter", "front", "back", "top", "other"}
FEW = 3
__doc__ += "".join(f"  {k:<20} {v[0]} (sane range {v[1]:g} to {v[2]:g})\n" for k, v in NUMERIC.items())
__doc__ += "".join(f"  {k:<20} one of {', '.join(sorted(v))}\n" for k, v in CATEGORICAL.items())
__doc__ += f"""  view                 one of {', '.join(sorted(VIEWS))} (on the pose, not in measures)
Other keys are summarised too, with an unknown-measure note (catches typos).

Checks (problem = exit 1; note = exit 1 only with --strict):
- not-a-number (problem): a numeric measure holds text.
- out-of-range (problem): a numeric value outside its sane range (degrees typed into a ratio field).
- bad-value (problem): a text measure or a view outside its allowed values.
- unknown-measure (note): a key that is not listed above.
- few-samples (note): a measure read on fewer than {FEW} used poses; a range needs more images.
Exit 2: the file is missing, not JSON, or has no "poses" list.

--json prints one object: {{"tool": "pose_ranges", "topic", "used", "skipped", "measures": {{key: {{"unit",
"n", "min", "median", "max", "images"}}}}, "counts": {{key: {{value: n}}}}, "problems", "notes"}}.
"""


class BadInput(Exception):
    pass


def load(path: Path):
    if not path.is_file():
        raise BadInput(f"{path}: no such file")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        raise BadInput(f"{path}: not valid JSON ({e})")
    if not isinstance(data, dict) or not isinstance(data.get("poses"), list):
        raise BadInput(f"{path}: no \"poses\" list (start from templates/pose_notes.json)")
    return data


def summarise(data, views, path):
    problems, notes = [], []
    values, counts, unknown = {}, {}, set()
    used = skipped = 0
    for k, pose in enumerate(data["poses"]):
        where = f"{path}: poses[{k}]"
        if not isinstance(pose, dict):
            problems.append({"kind": "bad-value", "msg": f"{where} is not an object"})
            continue
        img = pose.get("image", k + 1)
        view = pose.get("view")
        if view is not None and view not in VIEWS:
            problems.append({"kind": "bad-value", "msg": f"{where} view '{view}' (use one of {', '.join(sorted(VIEWS))})"})
        if pose.get("use") is False or (views and view not in views):
            skipped += 1
            continue
        used += 1
        for key, v in (pose.get("measures") or {}).items():
            if v is None or v == "":
                continue                                  # not readable on this image
            if key in CATEGORICAL:
                if v not in CATEGORICAL[key]:
                    problems.append({"kind": "bad-value", "msg": f"{where} {key} = '{v}' "
                                     f"(use one of {', '.join(sorted(CATEGORICAL[key]))})"})
                    continue
                counts.setdefault(key, {}).setdefault(v, 0)
                counts[key][v] += 1
                continue
            if key not in NUMERIC and key not in unknown:
                unknown.add(key)
                notes.append({"kind": "unknown-measure", "msg": f"{path}: '{key}' is not a known measure "
                              "(typo? custom keys are fine, define them in the notes)"})
            if isinstance(v, bool) or not isinstance(v, (int, float)):
                if key in NUMERIC or not isinstance(v, str):
                    problems.append({"kind": "not-a-number", "msg": f"{where} {key} = {v!r} (write a number)"})
                else:
                    counts.setdefault(key, {}).setdefault(v, 0)
                    counts[key][v] += 1
                continue
            if key in NUMERIC:
                unit, lo, hi = NUMERIC[key]
                if not lo <= v <= hi:
                    problems.append({"kind": "out-of-range", "msg": f"{where} {key} = {v} outside {lo:g}..{hi:g} "
                                     f"({unit}); wrong unit?"})
                    continue
            values.setdefault(key, []).append((v, img))
    measures = {}
    for key in sorted(values, key=lambda k: (k not in NUMERIC, list(NUMERIC).index(k) if k in NUMERIC else 0, k)):
        vs = [v for v, _ in values[key]]
        measures[key] = {"unit": NUMERIC.get(key, ("custom",))[0], "n": len(vs), "min": min(vs),
                         "median": round(statistics.median(vs), 3), "max": max(vs),
                         "images": [i for _, i in values[key]]}
        if len(vs) < FEW:
            notes.append({"kind": "few-samples", "msg": f"{path}: {key} read on {len(vs)} pose(s); "
                          f"read it on at least {FEW} before trusting the range"})
    return {"tool": "pose_ranges", "topic": data.get("topic", ""), "used": used, "skipped": skipped,
            "measures": measures, "counts": counts, "problems": problems, "notes": notes}


def markdown(rep):
    out = [f"## Pose ranges: {rep['topic'] or '(no topic)'}", "",
           f"{rep['used']} poses used, {rep['skipped']} skipped.", ""]
    if rep["measures"]:
        out += ["| Measure | Unit | n | Min | Median | Max | Images |", "|---|---|---|---|---|---|---|"]
        for k, m in rep["measures"].items():
            out.append(f"| {k} | {m['unit']} | {m['n']} | {m['min']:g} | {m['median']:g} | {m['max']:g} | "
                       f"{', '.join(map(str, m['images']))} |")
        out.append("")
    if rep["counts"]:
        out += ["| Measure | Counts |", "|---|---|"]
        for k, c in rep["counts"].items():
            out.append(f"| {k} | {', '.join(f'{v} {n}' for v, n in sorted(c.items(), key=lambda t: -t[1]))} |")
        out.append("")
    for p in rep["problems"]:
        out.append(f"PROBLEM {p['kind']}: {p['msg']}")
    for n in rep["notes"]:
        out.append(f"note {n['kind']}: {n['msg']}")
    return "\n".join(out)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="Pose notes to min/median/max ranges.")
    ap.add_argument("notes")
    ap.add_argument("--view", default="", help="comma-separated views to keep, e.g. side,three_quarter")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()
    views = {v.strip() for v in args.view.split(",") if v.strip()}
    try:
        bad = views - VIEWS
        if bad:
            raise BadInput(f"--view: unknown view {', '.join(sorted(bad))} (use {', '.join(sorted(VIEWS))})")
        rep = summarise(load(Path(args.notes)), views, args.notes)
    except BadInput as e:
        print(json.dumps({"tool": "pose_ranges", "error": str(e)}) if args.json else f"error: {e}")
        sys.exit(2)
    print(json.dumps(rep, ensure_ascii=False, indent=1) if args.json else markdown(rep))
    sys.exit(1 if rep["problems"] or (args.strict and rep["notes"]) else 0)


if __name__ == "__main__":
    main()
