#!/usr/bin/env python3
"""Process recordings with both profiles and build a local A/B review page.

Usage:
  uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib \
      python review.py build OUTDIR FILE [FILE ...] [--overrides overrides.json] [--iteration N]
                                                    [--title TEXT] [--jobs 6] [--checklists DIR]
      # DIR: checklists.csv and observations.csv from ebird_checklists.py; the page then suggests
      # a species and checklist for each recording
  python3 review.py serve OUTDIR [--port 8791]
      # serves OUTDIR on 127.0.0.1 (next free port if busy; the URL is printed), waits for
      # "Send feedback", writes OUTDIR/feedback.json
      # (+ feedback-<timestamp>.json) and exits 0. Standard library only.
  uv run --with ... python review.py finish OUTDIR
      # after the feedback: writes the accepted recordings, cut where the user set the trim, to
      # OUTDIR/accepted/ and lists them in accepted.csv (file, species, checklist, processing note)

OUTDIR gets (the input files are only read):
  index.html                    the review page (open through `serve`: playback needs http)
  processed/archive/<name>.wav  eBird/Macaulay version with the suggested trim (same sample format as the original)
  processed/listen/<name>.wav   light restoration (same sample format as the original)
  reports/<id>.json             detection results and every setting used
  audacity/<id>.md              the same processing as Audacity steps (see audacity.py)
  notes.csv                     file, profile, processing note to paste into media notes / Remarks
  audio/, img/                  16-bit previews (untrimmed) and spectrograms for the page
  build.json                    source files and overrides, read by `finish`

overrides.json (optional), applied in order; "*" matches every file, other keys match a
substring of the file name; "archive." / "listen." prefixes limit a key to one profile:
  {"*": {"listen.nr_db": 5},
   "great horned": {"species": "great horned owl", "listen.hp": 80, "skip": false,
                    "source": "external mic"}}      # source: a label shown on the card
"""
import csv
import json
import os
import re
import shutil
import sys
import threading
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILES_ORDER = ("archive", "listen")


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
    out = {"archive": {}, "listen": {}, "species": None, "focal": "", "skip": False, "source": None}
    for pat, d in (ov or {}).items():
        if pat != "*" and pat.lower() not in name.lower():
            continue
        for k, v in d.items():
            if k == "species":
                out["species"] = v
            elif k == "focal":           # species suggested on the page, instead of the file name's
                out["focal"] = v
            elif k == "skip":
                out["skip"] = bool(v)
            elif k == "source":          # free label shown on the card, e.g. "phone" or "mic"
                out["source"] = v
            elif "." in k:
                prof, key = k.split(".", 1)
                out.setdefault(prof, {})[key] = v
            else:
                for prof in PROFILES_ORDER:
                    out[prof][k] = v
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
    i, path, ov, out = args
    import numpy as np
    import soundfile as sf
    sys.path.insert(0, HERE)
    from cleanup import analyze, clean, public, suggest_trim
    import audacity as aud

    t_start = time.time()
    base = os.path.splitext(os.path.basename(path))[0]
    rid = f"{i:02d}"
    o = overrides_for(base, ov)
    species = o["species"] or species_of(base)
    x, sr = sf.read(path, dtype="float64", always_2d=False)
    subtype = sf.info(path).subtype
    mono_raw = (x.mean(1) if x.ndim > 1 else x)
    mono_raw = mono_raw - mono_raw.mean()
    Rs = {prof: analyze(x, sr, species=species, profile=prof, overrides=o[prof]) for prof in PROFILES_ORDER}
    trim = suggest_trim(Rs["listen"])
    reps, ys = {}, {}
    for prof, R in Rs.items():
        whole = clean(x, sr, dict(R, trim=[0.0, R["dur"]]))[0]     # the page needs both sides of the trim
        ys[prof] = whole.mean(1) if whole.ndim > 1 else whole
        R["trim"] = trim
        R["file"] = os.path.basename(path)
        y, R = clean(x, sr, R)
        dst = os.path.join(out, "processed", prof, base + ".wav")
        sf.write(dst, y.astype(np.float32), sr, subtype=subtype)
        reps[prof] = public(R)
        with open(os.path.join(out, "reports", f"{rid}_{prof}.json"), "w") as fh:
            json.dump(reps[prof], fh, indent=1, default=float)
    L = reps["listen"]
    fmax = nice_fmax(L, sr)
    # previews: everything at the listen version's level, one colour scale for all three
    ref = level_match(mono_raw, ys["listen"], sr, 0.0)
    arch = level_match(ys["archive"], ys["listen"], sr, 0.0)
    dur = L["dur"]
    vmax = None
    for k, z in (("listen", ys["listen"]), ("archive", arch), ("orig", ref)):
        z16 = np.clip(z, -1, 1).astype(np.float32)
        sf.write(os.path.join(out, "audio", f"{rid}_{k}.wav"), z16, sr, subtype="PCM_16")
        v = spec_img(z, sr, os.path.join(out, "img", f"{rid}_{k}.jpg"), dur, 0.0, fmax, vmax=vmax)
        vmax = vmax if vmax is not None else v
    with open(os.path.join(out, "audacity", f"{rid}.md"), "w") as fh:
        fh.write(aud.recipe_markdown(reps["listen"], reps["archive"]))
    m = re.match(r"(\d{4}-\d\d-\d\d)[ _](\d\d)[_:]?(\d\d)", base)
    loc = re.search(r"•\s*(.*?)(?:\b[A-Z]{2}\b|\)|$)", base)
    info = dict(id=rid, file=os.path.basename(path), species=species, fmax=fmax, sr=sr, source=o["source"],
                when=f"{m.group(1)} {m.group(2)}:{m.group(3)}" if m else "",
                where=(loc.group(1).strip(" ,(") if loc else ""), dur=dur,
                listen=reps["listen"], archive=reps["archive"], secs=round(time.time() - t_start, 1))
    print(f"{rid} done in {info['secs']:5.1f}s  {species}", flush=True)
    return info


def build(out, files, ov=None, iteration=1, title=None, jobs=6, checklists=None):
    for d in ("audio", "img", "reports", "audacity", "processed/archive", "processed/listen"):
        os.makedirs(os.path.join(out, d), exist_ok=True)
    todo = []
    for i, p in enumerate(files, 1):
        base = os.path.splitext(os.path.basename(p))[0]
        if overrides_for(base, ov)["skip"]:
            continue
        todo.append((i, p, ov, out))
    with ProcessPoolExecutor(max_workers=max(1, jobs)) as ex:
        recs = list(ex.map(work, todo))
    if checklists:
        sys.path.insert(0, HERE)
        import ebird_checklists as eb
        lists = eb.load(checklists)
        for r in recs:
            r["ebird"] = eb.suggest(r["file"], r["species"], lists)
            r["ebird"]["species"] = overrides_for(r["file"], ov)["focal"] or r["ebird"]["species"]
    with open(os.path.join(out, "notes.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "profile", "processing_note"])
        for r in recs:
            for prof in PROFILES_ORDER:
                w.writerow([r["file"], prof, r[prof]["processing_note"]])
    data = dict(iteration=iteration, title=title or "Recording cleanup review", recs=recs,
                built=time.strftime("%Y-%m-%d %H:%M"), overrides=ov or {})
    tpl = open(os.path.join(HERE, "review_template.html"), encoding="utf-8").read()
    html = tpl.replace("/*__DATA__*/null", json.dumps(data, ensure_ascii=False, default=float))
    with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as fh:
        fh.write(html)
    with open(os.path.join(out, "build.json"), "w") as fh:
        json.dump(dict(files={os.path.basename(p): os.path.abspath(p) for p in files}, overrides=ov or {}), fh,
                  indent=1, ensure_ascii=False)
    print("wrote", os.path.join(out, "index.html"))


def finish_one(args):
    path, rec, ov, out = args
    import numpy as np
    import soundfile as sf
    sys.path.insert(0, HERE)
    from cleanup import analyze, clean

    base = os.path.splitext(rec["file"])[0]
    o = overrides_for(base, ov)
    x, sr = sf.read(path, dtype="float64", always_2d=False)
    R = analyze(x, sr, species=o["species"] or species_of(base), profile=rec["version"], overrides=o[rec["version"]])
    R["trim"] = rec["trim"]
    y, R = clean(x, sr, R)
    sf.write(os.path.join(out, "accepted", rec["file"]), y.astype(np.float32), sr, subtype=sf.info(path).subtype)
    return R["processing_note"]


def finish(out, jobs=4):
    with open(os.path.join(out, "feedback.json")) as fh:
        recs = [r for r in json.load(fh)["recs"] if r["decision"] == "accept"]
    with open(os.path.join(out, "build.json")) as fh:
        b = json.load(fh)
    shutil.rmtree(os.path.join(out, "accepted"), ignore_errors=True)
    os.makedirs(os.path.join(out, "accepted"))
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        notes = list(ex.map(finish_one, [(b["files"][r["file"]], r, b["overrides"], out) for r in recs]))
    with open(os.path.join(out, "accepted.csv"), "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["file", "version", "species", "checklist", "start_s", "end_s", "processing_note", "comment"])
        w.writerows([r["file"], r["version"], r["species"], r["checklist"], *r["trim"], n, r["note"]]
                    for r, n in zip(recs, notes))
    print(f"{len(recs)} accepted recordings -> {os.path.join(out, 'accepted')}")


def serve(out, port):
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self, *a, **kw):
            super().__init__(*a, directory=out, **kw)

        def log_message(self, *a):
            pass

        def do_POST(self):
            if self.path.rstrip("/") != "/feedback":
                self.send_error(404)
                return
            body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
            fb = json.loads(body)
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            for name in ("feedback.json", f"feedback-{stamp}.json"):
                with open(os.path.join(out, name), "w") as fh:
                    json.dump(fb, fh, indent=1, ensure_ascii=False)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
            n = sum(1 for r in fb.get("recs", []) if r.get("note") or r.get("tags") or r.get("decision"))
            print(f"FEEDBACK {n} recording(s) -> {os.path.join(out, 'feedback.json')}", flush=True)
            threading.Thread(target=httpd.shutdown, daemon=True).start()

    for p in range(port, port + 20):          # the requested port may belong to another app
        try:
            httpd = ThreadingHTTPServer(("127.0.0.1", p), Handler)
            break
        except OSError:
            continue
    else:
        raise SystemExit(f"no free port in {port}-{port + 19}")
    print(f"serving http://127.0.0.1:{p}/index.html  (waiting for feedback)", flush=True)
    httpd.serve_forever()


def main(argv):
    if len(argv) < 2 or argv[0] not in ("build", "serve", "finish"):
        print(__doc__)
        return 2
    out = os.path.abspath(os.path.expanduser(argv[1]))

    def opt(name, default=None):
        return argv[argv.index(name) + 1] if name in argv else default
    if argv[0] == "serve":
        serve(out, int(opt("--port", 8791)))
        return 0
    if argv[0] == "finish":
        finish(out)
        return 0
    flags = {"--overrides", "--iteration", "--title", "--jobs", "--checklists"}
    files, skip = [], False
    for a in argv[2:]:
        if skip:
            skip = False
            continue
        if a in flags:
            skip = True
            continue
        files.append(a)
    for f in files:
        if os.path.abspath(f).startswith(out + os.sep):
            raise SystemExit(f"input inside the output folder: {f}")
    ov = None
    if opt("--overrides"):
        with open(opt("--overrides")) as fh:
            ov = json.load(fh)
    build(out, files, ov, int(opt("--iteration", 1)), opt("--title"), int(opt("--jobs", 6)),
          opt("--checklists"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
