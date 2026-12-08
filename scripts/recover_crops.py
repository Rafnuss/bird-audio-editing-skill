#!/usr/bin/env python3
"""Recover hand-made crops from their 32-bit float originals before cleaning.

A crop exported at 16-bit (or 24-bit integer) from a float original that went above 0 dBFS has
its peaks hard-clipped, although the original still holds them. This finds each crop inside an
original (cross-correlation), fits the gain the crop was exported with, and writes the matching
stretch of the original at that gain as 32-bit float: same start, end and level as the crop, but
with the peaks the export cut off. cleanup.py then brings them down by its level step (or declips
them when the original itself was overloaded).

Usage (inputs are only read):
  uv run --with numpy --with scipy --with soundfile python recover_crops.py CROPS_DIR ORIGINALS_DIR OUT_DIR
      [--min-corr 0.98]

Each crop is searched in the originals that share the longest file-name prefix with it (at least
10 characters, e.g. a date and time), else in all originals with its sample rate. OUT_DIR gets
<crop name>.wav for every crop found and recover.csv (crop, original, start_s, gain_db,
correlation, clipped samples in the crop, recovered peak dBFS, status). A crop that is not found,
or matches with a correlation below --min-corr, is listed and not written: use the crop as it is.
"""
import csv
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

AUDIO = (".wav", ".flac", ".aif", ".aiff")


def mono(x):
    return x.mean(1) if x.ndim > 1 else x


def locate(crop, orig, dec=8):
    """Sample offset of `crop` inside `orig` (coarse on a decimated copy, then refined)."""
    if len(orig) < len(crop):
        return None
    c, o = mono(crop), mono(orig)
    cd, od = signal.decimate(c, dec, ftype="fir"), signal.decimate(o, dec, ftype="fir")
    xc = signal.correlate(od, cd, "valid", method="fft")
    norm = np.sqrt(np.convolve(od ** 2, np.ones(len(cd)), "valid")) + 1e-12
    k = int(np.argmax(np.abs(xc) / norm)) * dec
    lo, hi = max(0, k - 4 * dec), min(len(o) - len(c), k + 4 * dec)
    best = max(range(lo, hi + 1), key=lambda s: abs(float(np.dot(o[s:s + len(c)], c))))
    return best


def fit(crop, seg):
    """Gain (least squares on the crop's unclipped samples) and correlation there."""
    c, s = mono(crop), mono(seg)
    ok = np.abs(c) < 0.98 * np.abs(c).max()
    if ok.sum() < 100:
        return None, 0.0
    g = float(np.dot(c[ok], s[ok]) / max(np.dot(s[ok], s[ok]), 1e-30))
    r = float(np.corrcoef(c[ok], s[ok])[0, 1])
    return g, r


def prefix_len(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 2
    crops_dir, orig_dir, out = argv[:3]
    min_corr = float(argv[argv.index("--min-corr") + 1]) if "--min-corr" in argv else 0.98
    if os.path.abspath(out) in (os.path.abspath(crops_dir), os.path.abspath(orig_dir)):
        raise SystemExit("OUT_DIR must be a new folder, not one of the inputs")
    os.makedirs(out, exist_ok=True)
    origs = sorted(f for f in os.listdir(orig_dir) if f.lower().endswith(AUDIO))
    rows = []
    for f in sorted(os.listdir(crops_dir)):
        if not f.lower().endswith(AUDIO):
            continue
        crop, sr = sf.read(os.path.join(crops_dir, f), dtype="float64", always_2d=False)
        stem = os.path.splitext(f)[0]
        pl = {o: prefix_len(stem, os.path.splitext(o)[0]) for o in origs}
        best_pl = max(pl.values(), default=0)
        cands = [o for o in origs if pl[o] == best_pl] if best_pl >= 10 else origs
        row = dict(crop=f, original="", start_s="", gain_db="", correlation="",
                   clipped_in_crop=int(np.sum(np.abs(crop) >= 0.999 * np.abs(crop).max())),
                   recovered_peak_dbfs="", status="not found")
        best = None
        for o in cands:
            info = sf.info(os.path.join(orig_dir, o))
            if info.samplerate != sr or info.frames < len(crop):
                continue
            x, _ = sf.read(os.path.join(orig_dir, o), dtype="float64", always_2d=False)
            if (x.ndim > 1) != (crop.ndim > 1):
                x = mono(x)
                crop_m = mono(crop)
            else:
                crop_m = crop
            k = locate(crop_m, x)
            if k is None:
                continue
            seg = x[k:k + len(crop_m)]
            g, r = fit(crop_m, seg)
            if g and (best is None or r > best[3]):
                best = (o, k, g, r, seg)
        if best:
            o, k, g, r, seg = best
            row.update(original=o, start_s=round(k / sr, 4), gain_db=round(20 * np.log10(abs(g)), 2),
                       correlation=round(r, 5))
            if r >= min_corr:
                y = g * seg
                sf.write(os.path.join(out, os.path.splitext(f)[0] + ".wav"), y.astype(np.float32), sr,
                         subtype="FLOAT")
                row.update(recovered_peak_dbfs=round(20 * np.log10(np.abs(y).max() + 1e-12), 2), status="recovered")
            else:
                row["status"] = f"correlation below {min_corr}: use the crop"
        rows.append(row)
        print(f"{row['status']:>10}  {f}  <- {row['original']}", flush=True)
    with open(os.path.join(out, "recover.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["crop"])
        w.writeheader()
        w.writerows(rows)
    print(f"{sum(r['status'] == 'recovered' for r in rows)} of {len(rows)} recovered -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
