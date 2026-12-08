#!/usr/bin/env python3
"""Copy processed recordings into one folder per eBird checklist, matched by date and time.

Usage:
  python3 by_checklist.py CHECKLISTS.csv SRC_DIR OUT_DIR [--observations OBS.csv] [--before-min 15]
                          [--subdir NAME] [--move] [--label TEXT] [--replace]

CHECKLISTS.csv: one row per checklist with the eBird API 2.0 field names subId, isoObsDate
("YYYY-MM-DD HH:MM"), locName, latitude, longitude (e.g. from the API's checklist feed, or
"My eBird Data" renamed to these columns). OBS.csv: subId, commonName per observation.
SRC_DIR: the WAV files to copy, named "YYYY-MM-DD HHMM ..." or "YYYY-MM-DD HH_MM...", for example
the review's processed/listen folder.

A recording goes to the latest checklist of the same day that started at or before it; one made
up to --before-min minutes before a checklist started goes to that checklist. The rest go to
"_no checklist". OUT_DIR/index.csv lists every file with its checklist, the minutes since the
checklist started, the distance to the checklist location when the file name has coordinates
(Merlin style with decimal commas, "(46,948, -7,447)"), and, with --observations, whether a word of the file name matches a
species on that checklist (a hint only). Files are copied (SRC_DIR is not changed) unless --move.
--subdir puts them in OUT_DIR/<checklist>/NAME/ (for a second set, e.g. the unprocessed files);
--label fills the index's "version" column (default: SRC_DIR's folder name). A second run adds its
rows to an existing index.csv; --replace overwrites files of the same name and that label's rows
(for a re-run of the processing).
"""
import csv
import math
import os
import re
import shutil
import sys
from datetime import datetime, timedelta


def when(name):
    m = re.match(r"(\d{4}-\d\d-\d\d)[ _](\d\d)[_:]?(\d\d)", name)
    return datetime.strptime(" ".join(m.groups()), "%Y-%m-%d %H %M") if m else None


def safe(s):
    return re.sub(r'[/:\\?*"<>|]', "-", s).strip()


def main(argv):
    opts = {"--observations": None, "--before-min": "15", "--subdir": "", "--label": None}
    move = "--move" in argv
    replace = "--replace" in argv
    argv = [a for a in argv if a not in ("--move", "--replace")]
    pos = []
    it = iter(argv)
    for a in it:
        if a in opts:
            opts[a] = next(it)
        else:
            pos.append(a)
    ckf, src, out = pos
    CL = list(csv.DictReader(open(ckf, encoding="utf-8-sig")))
    for c in CL:
        c["t"] = datetime.strptime(c["isoObsDate"], "%Y-%m-%d %H:%M")
    sp = {}
    if opts["--observations"]:
        for o in csv.DictReader(open(opts["--observations"], encoding="utf-8-sig")):
            sp.setdefault(o["subId"], []).append(o["commonName"])
    before = timedelta(minutes=float(opts["--before-min"]))
    label = opts["--label"] or os.path.basename(os.path.normpath(src))
    os.makedirs(out, exist_ok=True)
    rows = []
    for f in sorted(os.listdir(src)):
        if not f.lower().endswith(".wav"):
            continue
        t = when(f)
        day = [c for c in CL if t and c["t"].date() == t.date()]
        cand = [c for c in day if c["t"] <= t + before]
        c = max(cand, key=lambda c: c["t"]) if cand else None
        if c:
            folder = c["subId"]
        else:
            folder = "_no checklist"
        dist, hit = "", ""
        xy = re.search(r"\((-?\d+),(\d+), (-?\d+),(\d+)\)", f)       # any hemisphere
        if c and xy:
            lat, lon = float(f"{xy[1]}.{xy[2]}"), float(f"{xy[3]}.{xy[4]}")
            dist = round(111 * math.hypot(lat - float(c["latitude"]),
                                          (lon - float(c["longitude"])) * math.cos(math.radians(lat))), 1)
        if c and sp:
            words = set(re.sub(r"[^a-z ]", " ", f.lower()).split()) - {"wav", "call", "song", "the", "and"}
            hit = "; ".join(s for s in sp.get(c["subId"], [])
                            if {w for w in re.sub(r"[^a-z ]", " ", s.lower()).split() if len(w) > 3} & words)
        dst = os.path.join(out, folder, opts["--subdir"])
        os.makedirs(dst, exist_ok=True)
        if os.path.exists(os.path.join(dst, f)) and not replace:
            sys.exit(f"exists, not overwritten: {os.path.join(dst, f)}")
        (shutil.move if move else shutil.copy2)(os.path.join(src, f), os.path.join(dst, f))
        rows.append(dict(version=label, file=f, recorded=f"{t:%Y-%m-%d %H:%M}" if t else "", checklist=c["subId"] if c else "",
                         checklist_start=f"{c['t']:%Y-%m-%d %H:%M}" if c else "",
                         minutes_after_start=round((t - c["t"]).total_seconds() / 60) if c else "",
                         km_from_checklist=dist, location=c["locName"] if c else "",
                         species_on_checklist=hit, folder=os.path.join(folder, opts["--subdir"])))
    if not rows:
        sys.exit(f"no WAV files in {src}")
    idx = os.path.join(out, "index.csv")
    old = list(csv.DictReader(open(idx, encoding="utf-8"))) if os.path.exists(idx) else []
    for r in old:
        r.setdefault("version", "")
    if replace:
        old = [r for r in old if r["version"] != label]
    rows = sorted(old + rows, key=lambda r: (r["recorded"], r["version"], r["file"]))
    with open(idx, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[-1]), extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    new = [r for r in rows if r["version"] == label]
    n = len({r["checklist"] for r in new if r["checklist"]})
    print(f"{len(new)} files -> {n} checklists, {sum(not r['checklist'] for r in new)} without; {idx}")


if __name__ == "__main__":
    main(sys.argv[1:])
