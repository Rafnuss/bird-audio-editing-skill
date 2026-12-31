#!/usr/bin/env python3
"""Fetch one observer's eBird checklists for the days of the recordings, and suggest the checklist
and species of each recording.

Usage:
  python3 ebird_checklists.py "OBSERVER NAME" REGION OUT_DIR FILE...

OBSERVER NAME as shown on eBird (public checklists only); REGION is an eBird region code (KE, CH-BE).
The API key is read from the environment variable EBIRD_API_KEY. Days come from the file names
("YYYY-MM-DD HHMM ..." or "YYYY-MM-DD HH_MM...").

Writes OUT_DIR/checklists.csv (subId, isoObsDate, durationHrs, locName, latitude, longitude) and
OUT_DIR/observations.csv (subId, commonName), read by `review.py build --checklists OUT_DIR` and
by_checklist.py. Standard library only.
"""
import csv
import difflib
import json
import os
import re
import sys
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta

from by_checklist import when

MARGIN = timedelta(minutes=15)       # a recording this close to a checklist still belongs to it


def get(path):
    req = urllib.request.Request(f"https://api.ebird.org/v2/{path}",
                                 headers={"X-eBirdApiToken": os.environ["EBIRD_API_KEY"]})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def fetch(observer, region, out, files):
    days = sorted({t.date() for t in (when(os.path.basename(f)) for f in files) if t})
    lists = []
    pool = ThreadPoolExecutor(4)
    feeds = pool.map(get, [f"product/lists/{region}/{d:%Y/%m/%d}?maxResults=200" for d in days])
    for d, feed in zip(days, feeds):
        mine = [c for c in feed if c.get("userDisplayName") == observer]
        print(f"{d}: {len(mine)} checklists" + (" (feed full at 200: use a smaller region)" if len(feed) == 200 else ""))
        lists += mine
    ids = [c["subId"] for c in lists]
    views = dict(zip(ids, pool.map(get, [f"product/checklist/view/{i}" for i in ids])))
    codes = sorted({o["speciesCode"] for v in views.values() for o in v["obs"]})
    names = {}
    for i in range(0, len(codes), 200):
        for t in get(f"ref/taxonomy/ebird?fmt=json&species={','.join(codes[i:i + 200])}"):
            names[t["speciesCode"]] = t["comName"]
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "checklists.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["subId", "isoObsDate", "durationHrs", "locName", "latitude", "longitude"])
        for c in sorted(lists, key=lambda c: c["isoObsDate"]):
            w.writerow([c["subId"], c["isoObsDate"], views[c["subId"]].get("durationHrs", 0),
                        c["loc"]["name"], c["loc"]["lat"], c["loc"]["lng"]])
    with open(os.path.join(out, "observations.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["subId", "commonName"])
        w.writerows([s, names[o["speciesCode"]]] for s, v in views.items() for o in v["obs"])
    print(f"{len(lists)} checklists, {len(codes)} species -> {out}")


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
    day = [c for c in lists if t and c["start"].date() == t.date()]
    running = [c for c in day if c["start"] - MARGIN <= t <= c["end"] + MARGIN]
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
    if len(sys.argv) < 5:
        sys.exit(__doc__)
    fetch(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
