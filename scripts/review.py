#!/usr/bin/env python3
"""Process recordings and build a local A/B review page.

Every recording goes through the review on its own: the page shows the open ones, each click is
saved at once, and the page follows what the commands below do (no reload).

Usage (PY = uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python):
  PY review.py add OUTDIR FILE [FILE ...] [--open N] [--jobs 4] [--title TEXT] [--checklists DIR]
                                          [--recorder "MAKE MODEL"]
      # processes the files OUTDIR does not hold yet and puts them on the page; with --open, only as
      # many as needed to have N open. DIR: checklists.csv and observations.csv from
      # ebird_checklists.py, to suggest species and checklist. The options are kept for the next add
  python3 review.py serve OUTDIR [--port 8791]
      # serves the page on 127.0.0.1 (next free port if busy; the URL is printed) until stopped
  python3 review.py wait OUTDIR [--quiet 20] [--again]
      # waits for decisions, until the last one is QUIET seconds old (time to undo a click), then
      # prints the new ones, one JSON line each, and exits. --again: first those already printed
      # but not yet redone or finished (after an interrupted session)
  PY review.py redo OUTDIR ID [ID ...]
      # processes again with the overrides and the trim the user set; back on the page as a new iteration
  PY review.py finish OUTDIR ID [ID ...]
      # accepted: writes the recording, cut at the user's trim, to OUTDIR/accepted/ and lists it in
      # accepted.csv with species, checklist, media note and the other eBird fields. Not used: only
      # closed. Both leave the page

OUTDIR gets (the input files are only read):
  index.html, page.json         the page (open through `serve`) and its options
  recs/<id>.json                one recording: source, iteration, report, open or done
  decisions/<id>.json           the user's last decision on it, until `redo`
  processed/<name>.wav          processed, with the suggested trim (same sample format as the original)
  reports/<id>.json             detection results and every setting used
  audacity/<id>.md              the same processing as Audacity steps (see audacity.py)
  audio/, img/                  16-bit previews (untrimmed) and spectrograms for the page

OUTDIR/overrides.json (optional), applied in order; "*" matches every file, other keys match a
substring of the file name:
  {"*": {"nr_db": 5},
   "great horned": {"species": "great horned owl", "hp": 80,
                    "source": "external mic"}}      # source: a label shown on the card
"""
import argparse
import csv
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
EBIRD = ("additional_species", "sounds", "playback", "behaviors", "rating", "recorder", "microphone", "accessories")


def species_of(base):
    """Species words from Merlin-style names: '2026-11-24 0741 Nov 24 • (lat, lon) ferr pygmy owl'
    or '... • Place, CC species words' (CC = a two-letter country code); else the name minus a
    leading date and time."""
    m = re.search(r"(?:\b[A-Z]{2}\b|\))\s*(.*)$", base)
    s = m.group(1) if m else re.sub(r"^\d{4}-\d\d-\d\d[ _]\d\d[_:]?\d\d\s*", "", base)
    s = re.sub(r"^[A-Z][a-z]{2} \d{1,2}\b\s*(•\s*)?", "", s.strip(" -_"))   # "Nov 26 bl crowned" -> "bl crowned"
    s = re.sub(r"[_\s]+", " ", s).strip()
    return s or base


def overrides_for(name, ov):
    out = {"set": {}, "species": None, "focal": "", "source": None}
    for pat, d in (ov or {}).items():
        if pat != "*" and pat.lower() not in name.lower():
            continue
        for k, v in d.items():
            if k == "species":
                out["species"] = v
            elif k == "focal":           # species suggested on the page, instead of the file name's
                out["focal"] = v
            elif k == "source":          # free label shown on the card, e.g. "phone" or "mic"
                out["source"] = v
            else:
                out["set"][k] = v
    return out


def spec_img(x, sr, path, dur, offset, fmax, vmax=None, W=1600, H=260):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    from scipy import signal

    f, t, S = signal.spectrogram(x, sr, nperseg=1024, noverlap=768)
    k = f <= fmax
    SdB = 10 * np.log10(S[k] + 1e-20)
    if vmax is None:
        vmax = float(np.percentile(SdB, 99.8))
    dt = t[1] - t[0] if len(t) > 1 else 0.01
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    fig.patch.set_facecolor("#3a3d42")
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_axis_off()
    ax.imshow(SdB, origin="lower", aspect="auto", cmap="magma", vmin=vmax - 75, vmax=vmax,
              extent=[offset + t[0] - dt / 2, offset + t[-1] + dt / 2, 0, f[k][-1]], interpolation="nearest")
    ax.set_xlim(0, dur)
    ax.set_ylim(0, fmax)
    fig.savefig(path, dpi=100, facecolor=fig.get_facecolor(), pil_kwargs={"quality": 85})
    plt.close(fig)
    return vmax


def nice_fmax(R, sr):
    hi = (R.get("bird_band") or [0, 6000])[1]
    fm = max(4000, 1.4 * hi)
    if R.get("band_edge"):
        fm = max(fm, 1.15 * R["band_edge"])
    if R["lp"]["hz"] and 2 * R["lp"]["hz"] < hi:      # a high-cut chosen for a low voice
        fm = 2 * R["lp"]["hz"]
    for step in (4000, 6000, 8000, 10000, 12000, 16000, 20000):
        if fm <= step:
            fm = step
            break
    return int(min(fm, sr / 2))


def level_match(ref, target, sr, t0):
    """Scale `ref` so its 99.95th percentile (kept part) matches `target`; soft-limit."""
    import numpy as np
    sys.path.insert(0, HERE)
    from cleanup import soft_limit

    s0 = int(t0 * sr)
    a = np.percentile(np.abs(ref[s0:s0 + len(target)]), 99.95)
    b = np.percentile(np.abs(target), 99.95)
    y = ref * (b / max(a, 1e-12))
    return soft_limit(y)


def work(args):
    rid, path, ov, out, trim = args
    import numpy as np
    import soundfile as sf
    sys.path.insert(0, HERE)
    from cleanup import analyze, clean, public, suggest_trim
    import audacity as aud

    t_start = time.time()
    base = os.path.splitext(os.path.basename(path))[0]
    o = overrides_for(os.path.basename(path), ov)
    species = o["species"] or species_of(base)
    x, sr = sf.read(path, dtype="float64", always_2d=False)
    subtype = sf.info(path).subtype
    mono_raw = (x.mean(1) if x.ndim > 1 else x)
    mono_raw = mono_raw - mono_raw.mean()
    R = analyze(x, sr, species=species, overrides=o["set"])
    whole = clean(x, sr, dict(R, trim=[0.0, R["dur"]]), join=False)[0]    # the page needs both sides of the trim
    whole = whole.mean(1) if whole.ndim > 1 else whole
    R["trim"] = trim or suggest_trim(R)
    R["file"] = os.path.basename(path)
    y, R = clean(x, sr, R)
    sf.write(os.path.join(out, "processed", base + ".wav"), y.astype(np.float32), sr, subtype=subtype)
    rep = public(R)
    with open(os.path.join(out, "reports", f"{rid}.json"), "w") as fh:
        json.dump(rep, fh, indent=1, default=float)
    fmax = nice_fmax(rep, sr)
    # previews: both at the processed level, one colour scale
    ref = level_match(mono_raw, whole, sr, 0.0)
    dur = rep["dur"]
    vmax = None
    for k, z in (("proc", whole), ("orig", ref)):
        z16 = np.clip(z, -1, 1).astype(np.float32)
        sf.write(os.path.join(out, "audio", f"{rid}_{k}.wav"), z16, sr, subtype="PCM_16")
        v = spec_img(z, sr, os.path.join(out, "img", f"{rid}_{k}.jpg"), dur, 0.0, fmax, vmax=vmax)
        vmax = vmax if vmax is not None else v
    with open(os.path.join(out, "audacity", f"{rid}.md"), "w") as fh:
        fh.write(aud.recipe_markdown(rep))
    m = re.match(r"(\d{4}-\d\d-\d\d)[ _](\d\d)[_:]?(\d\d)", base)
    loc = re.search(r"•\s*(.*?)(?:\b[A-Z]{2}\b|\)|$)", base)
    info = dict(id=rid, file=os.path.basename(path), species=species, fmax=fmax, sr=sr, source=o["source"],
                when=f"{m.group(1)} {m.group(2)}:{m.group(3)}" if m else "",
                where=(loc.group(1).strip(" ,(") if loc else ""), dur=dur,
                cuts=o["set"].get("cut_s", []), proc=rep, secs=round(time.time() - t_start, 1))
    print(f"{rid} done in {info['secs']:5.1f}s  {species}", flush=True)
    return info


def read(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def write(path, data):
    """In one step: the server and the commands read each other's files."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path + ".tmp", "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1, ensure_ascii=False, default=float)
    os.replace(path + ".tmp", path)


def records(out):
    return [read(f) for f in sorted(glob.glob(os.path.join(out, "recs", "*.json")))]


def decision(out, rid):
    return read(os.path.join(out, "decisions", f"{rid}.json"))


def process(out, todo, jobs):
    """todo: (id, path, iteration, last decision or None). Each card appears when it is ready."""
    for d in ("audio", "img", "reports", "audacity", "processed"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    ov = read(os.path.join(out, "overrides.json"), {})
    page = read(os.path.join(out, "page.json"))
    lists = None
    if page["checklists"]:
        sys.path.insert(0, HERE)
        import ebird_checklists as eb
        lists = eb.load(page["checklists"])
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        runs = [(t, ex.submit(work, (t[0], t[1], ov, out, t[3] and t[3]["trim"]))) for t in todo]
        for (rid, path, iteration, last), run in runs:
            r = dict(run.result(), path=os.path.abspath(path), iteration=iteration, state="open")
            if lists is not None:
                r["ebird"] = eb.suggest(r["file"], r["species"], lists)
            # a species asked for in a comment, else the one the user chose, else the checklist's
            r["suggested"] = (overrides_for(r["file"], ov)["focal"] or last and last["species"]
                              or r.get("ebird", {}).get("species", ""))
            if last:
                r["asked"] = ", ".join([*last["tags"], *([last["note"]] if last["note"] else [])])
                os.remove(os.path.join(out, "decisions", f"{rid}.json"))
            write(os.path.join(out, "recs", f"{rid}.json"), r)


def add(out, files, n_open=None, jobs=4, **options):
    page = read(os.path.join(out, "page.json"), dict(title="Recordings to review", checklists="", recorder=""))
    page.update({k: v for k, v in options.items() if v is not None})
    if page["checklists"]:
        page["checklists"] = os.path.abspath(os.path.expanduser(page["checklists"]))
        sys.path.insert(0, HERE)
        import ebird_checklists as eb
        page["species"] = sorted({s for c in eb.load(page["checklists"]) for s in c["species"]})
    write(os.path.join(out, "page.json"), page)
    shutil.copy(os.path.join(HERE, "review_template.html"), os.path.join(out, "index.html"))
    recs = records(out)
    known = {r["path"] for r in recs}
    new = [f for f in files if os.path.abspath(f) not in known]
    names = {r["file"] for r in recs}
    for f in new:                             # outputs are named after the file
        if os.path.basename(f) in names:
            raise SystemExit(f"another recording with this name is in {out}, use another OUTDIR: {f}")
        names.add(os.path.basename(f))
    if n_open is not None:
        new = new[:max(0, n_open - sum(r["state"] == "open" for r in recs))]
    first = max((int(r["id"]) for r in recs), default=0) + 1
    process(out, [(f"{i:03d}", f, 1, None) for i, f in enumerate(new, first)], jobs)
    print(f"{len(new)} added, {sum(r['state'] == 'open' for r in records(out))} open")


def redo(out, ids, jobs=4):
    recs = {r["id"]: r for r in records(out)}
    process(out, [(i, recs[i]["path"], recs[i]["iteration"] + 1, decision(out, i)) for i in ids], jobs)


def finish_one(args):
    rec, d, ov, out = args
    import numpy as np
    import soundfile as sf
    sys.path.insert(0, HERE)
    from cleanup import analyze, clean

    base = os.path.splitext(rec["file"])[0]
    o = overrides_for(rec["file"], ov)
    x, sr = sf.read(rec["path"], dtype="float64", always_2d=False)
    R = analyze(x, sr, species=o["species"] or species_of(base), overrides=o["set"])
    R["trim"] = d["trim"]
    y, R = clean(x, sr, R)
    sf.write(os.path.join(out, "accepted", rec["file"]), y.astype(np.float32), sr, subtype=sf.info(rec["path"]).subtype)
    return R["processing_note"]


def finish(out, ids, jobs=4):
    os.makedirs(os.path.join(out, "accepted"), exist_ok=True)
    ov = read(os.path.join(out, "overrides.json"), {})
    todo = [(r, decision(out, r["id"])) for r in records(out) if r["id"] in ids]
    yes = [(r, d, ov, out) for r, d in todo if d["decision"] == "accept"]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        notes = {a[0]["id"]: n for a, n in zip(yes, ex.map(finish_one, yes))}
    for r, d in todo:
        # the automatic part of the note follows the final processing; a focal species set since the
        # card was shown comes from the comment and wins over the one on the card
        note = notes.get(r["id"], "")
        focal = overrides_for(r["file"], ov)["focal"]
        final = dict(d, media_note=(d.get("media_note") or note).replace(r["proc"]["processing_note"], note),
                     species=focal if focal and focal != r.get("suggested") else d["species"])
        write(os.path.join(out, "recs", f"{r['id']}.json"), dict(r, state="done", final=final))
    with open(os.path.join(out, "accepted.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "file", "species", "checklist", "start_s", "end_s", "media_note", *EBIRD, "comment"])
        for r in records(out):
            f = r.get("final")
            if f and f["decision"] == "accept":
                w.writerow([r["id"], r["file"], f["species"], f["checklist"], *f["trim"], f["media_note"],
                            *("; ".join(v) if isinstance(v, list) else v for v in (f.get(k, "") for k in EBIRD)),
                            f["note"]])
    print(f"{len(yes)} accepted -> {os.path.join(out, 'accepted')}, {len(todo) - len(yes)} not used")


def wait(out, quiet=20, again=False):
    if again:
        for r in records(out):
            d = decision(out, r["id"])
            if r["state"] == "open" and d and d.get("taken"):
                print(json.dumps(d, ensure_ascii=False), flush=True)
    while True:
        new = [f for f in sorted(glob.glob(os.path.join(out, "decisions", "*.json"))) if not read(f).get("taken")]
        if new and time.time() - max(map(os.path.getmtime, new)) >= quiet:
            break
        time.sleep(1)
    for f in new:
        d = read(f)
        write(f, dict(d, taken=True))
        print(json.dumps(d, ensure_ascii=False), flush=True)


def birdnet(out, d):
    """What BirdNET hears in the original between the trim edges, near the chosen checklist."""
    rec = read(os.path.join(out, "recs", f"{d['id']}.json"))
    cmd = ["uv", "run", "-q", "--python", "3.12", "--with", "birdnet", "python", os.path.join(HERE, "birdnet_check.py"),
           rec["path"], str(d["trim"][0]), str(d["trim"][1]), "--species", d["species"]]
    page = read(os.path.join(out, "page.json"))
    if page["checklists"] and d["checklist"]:
        sys.path.insert(0, HERE)
        import ebird_checklists as eb
        c = next(c for c in eb.load(page["checklists"]) if c["subId"] == d["checklist"])
        if c["latitude"]:
            cmd += ["--place", c["latitude"], c["longitude"], f"{c['start']:%Y-%m-%d}"]
    p = subprocess.run(cmd, capture_output=True, text=True, env=dict(os.environ, OMP_NUM_THREADS="1"))
    if p.returncode:
        print(p.stderr, file=sys.stderr, flush=True)
        return dict(error="BirdNET did not run")
    return json.loads(p.stdout.splitlines()[-1])


def serve(out, port):
    one = threading.Lock()                    # one BirdNET check at a time

    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=out, **kw)

        def log_message(self, *a):
            pass

        def reply(self, data, code=200):
            body = json.dumps(data, ensure_ascii=False).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path != "/state":
                return super().do_GET()
            recs = records(out)
            left = [r for r in recs if r["state"] == "open"]
            dec = {r["id"]: decision(out, r["id"]) for r in left}
            self.reply(dict(read(os.path.join(out, "page.json")), recs=left, done=len(recs) - len(left),
                            decisions={k: v for k, v in dec.items() if v}))

        def do_POST(self):
            if self.path not in ("/decide", "/birdnet"):
                return self.send_error(404)
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            if self.path == "/birdnet":
                with one:
                    return self.reply(birdnet(out, d))
            rec = next((r for r in records(out) if r["id"] == d["id"]), None)
            if not rec or rec["state"] != "open" or rec["iteration"] != d["iteration"] or \
                    (decision(out, d["id"]) or {}).get("taken"):
                return self.reply(dict(error="already being processed"), 409)
            f = os.path.join(out, "decisions", f"{rec['id']}.json")
            if d["decision"]:
                write(f, d)
            elif os.path.exists(f):
                os.remove(f)
            self.reply(dict(ok=True))

    for p in range(port, port + 20):          # the requested port may belong to another app
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit(f"no free port in {port}-{port + 19}")
    print(f"serving http://127.0.0.1:{p}/index.html", flush=True)
    httpd.serve_forever()


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["add", "serve", "wait", "redo", "finish"])
    ap.add_argument("out")
    ap.add_argument("items", nargs="*", help="files (add) or ids (redo, finish)")
    ap.add_argument("--open", type=int)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--title")
    ap.add_argument("--checklists")
    ap.add_argument("--recorder")
    ap.add_argument("--port", type=int, default=8791)
    ap.add_argument("--quiet", type=float, default=20)
    ap.add_argument("--again", action="store_true")
    a = ap.parse_args(argv)
    out = os.path.abspath(os.path.expanduser(a.out))
    if a.command == "add":
        for f in a.items:
            if os.path.abspath(f).startswith(out + os.sep):
                raise SystemExit(f"input inside the output folder: {f}")
        add(out, a.items, a.open, a.jobs, title=a.title, checklists=a.checklists, recorder=a.recorder)
    elif a.command == "serve":
        serve(out, a.port)
    elif a.command == "wait":
        wait(out, a.quiet, a.again)
    elif a.command == "redo":
        redo(out, a.items, a.jobs)
    else:
        finish(out, a.items, a.jobs)


if __name__ == "__main__":
    main(sys.argv[1:])
