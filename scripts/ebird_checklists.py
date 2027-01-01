#!/usr/bin/env python3
"""Read eBird checklists by number, and suggest the checklist and species of each recording.

Usage:
  python3 ebird_checklists.py OUT_DIR ID...

ID: checklist numbers (S123456789, the S can be left out), all those of the days of the recordings, listed from
My eBird or a trip report in the user's browser (snippets in SKILL.md). The API cannot list them reliably: it
gives at most 200 checklists per region and day. The API key is read from the environment variable EBIRD_API_KEY.

Writes OUT_DIR/checklists.csv (subId, isoObsDate, durationHrs, locName, latitude, longitude) and
OUT_DIR/observations.csv (subId, commonName), read by `review.py add --checklists OUT_DIR` and
by_checklist.py. Standard library only.
"""
import csv
import difflib
import json
import os
import re
import sys
import time
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from by_checklist import when

MARGIN = timedelta(minutes=15)       # a recording this close to a checklist still belongs to it


def get(path):
    req = urllib.request.Request(f"https://api.ebird.org/v2/{path}",
                                 headers={"X-eBirdApiToken": os.environ["EBIRD_API_KEY"]})
    for left in (2, 1, 0):                    # eBird drops a connection now and then
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except OSError:
            if not left:
                raise
            time.sleep(2)


def fetch(out, ids):
    ids = list(dict.fromkeys("S" + i.lstrip("S") for i in ids))
    pool = ThreadPoolExecutor(4)
    views = dict(zip(ids, pool.map(get, [f"product/checklist/view/{i}" for i in ids])))
    # a checklist has no coordinates of its own: they are in the day's feed of its location
    days = sorted({(v["locId"], v["obsDt"][:10].replace("-", "/")) for v in views.values()})
    feeds = pool.map(get, [f"product/lists/{place}/{d}?maxResults=200" for place, d in days])
    loc = {c["subId"]: c["loc"] for feed in feeds for c in feed}
    codes = sorted({o["speciesCode"] for v in views.values() for o in v["obs"]})
    names = {}
    for i in range(0, len(codes), 200):
        for t in get(f"ref/taxonomy/ebird?fmt=json&species={','.join(codes[i:i + 200])}"):
            names[t["speciesCode"]] = t["comName"]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "checklists.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["subId", "isoObsDate", "durationHrs", "locName", "latitude", "longitude"])
        for s, v in sorted(views.items(), key=lambda x: x[1]["obsDt"]):
            at = loc.get(s, {"name": v["locId"], "lat": "", "lng": ""})
            w.writerow([s, v["obsDt"], v.get("durationHrs", 0), at["name"], at["lat"], at["lng"]])
    with open(os.path.join(out, "observations.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["subId", "commonName"])
        w.writerows([s, names[o["speciesCode"]]] for s, v in views.items() for o in v["obs"])
    print(f"{len(ids)} checklists, {len(codes)} species -> {out}")
    if set(ids) - set(loc):
        print("no location name or coordinates for", *sorted(set(ids) - set(loc)))


def load(folder):
    with open(os.path.join(folder, "checklists.csv"), encoding="utf-8") as fh:
        lists = list(csv.DictReader(fh))
    with open(os.path.join(folder, "observations.csv"), encoding="utf-8") as fh:
        obs = list(csv.DictReader(fh))
    for c in lists:
        c["start"] = datetime.strptime(c["isoObsDate"], "%Y-%m-%d %H:%M")
        c["end"] = c["start"] + timedelta(hours=float(c["durationHrs"] or 0))
        c["species"] = [o["commonName"] for o in obs if o["subId"] == c["subId"]]
    return lists


def words(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return [w for w in re.split(r"[^a-z]+", s) if len(w) > 3 and w not in ("call", "song", "like", "with", "hand")]


def matches(hint, species):
    """Species whose name shares most words with the hint (spelling mistakes allowed)."""
    H = words(hint)
    score = {s: sum(bool(difflib.get_close_matches(h, words(s), 1, 0.8)) for h in H) for s in species}
    best = max(score.values(), default=0)
    return [s for s in score if best and score[s] == best]


def suggest(name, hint, lists):
    """Checklists of the recording's day, the suggested one, the species matching the hint on it and
    why. Checklists running at that time come first, and among them those with a matching species;
    otherwise the last one started before the recording."""
    t = when(name)
    def runs(c):
        return c["start"] - MARGIN <= t <= c["end"] + MARGIN
    day = [c for c in lists if t and (c["start"].date() == t.date() or runs(c))]
    running = [c for c in day if runs(c)]
    pool = running or [c for c in day if c["start"] <= t]
    hits = [c for c in running if matches(hint, c["species"])]
    pick = max(hits or pool, key=lambda c: c["start"]) if pool else None
    found = matches(hint, pick["species"]) if pick else []
    if not pick:
        why = "no checklist that day before this recording" if day else "no checklist that day"
    elif t < pick["start"]:
        why = f"starts {(pick['start'] - t).seconds // 60} min after the recording"
    elif t <= pick["end"]:
        why = "running at the time of the recording"
    else:
        why = f"ended {(t - pick['end']).seconds // 60} min before the recording"
    return dict(checklist=pick["subId"] if pick else "", species=found[0] if len(found) == 1 else "",
                matches=found, why=why,
                day=[dict(id=c["subId"], start=f"{c['start']:%H:%M}", end=f"{c['end']:%H:%M}", loc=c["locName"],
                          species=c["species"]) for c in day])


if __name__ == "__main__":
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    fetch(sys.argv[1], sys.argv[2:])
