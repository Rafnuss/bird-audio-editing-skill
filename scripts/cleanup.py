#!/usr/bin/env python3
"""Detect and repair common problems in bird field recordings, conservatively.

Two profiles (see references/archive-rules.md for why):
  archive  upload version (eBird / Macaulay, xeno-canto): trim handling at the ends, a low-cut
           only when wind/rumble is strong (<= 500 Hz, 1 kHz in strong wind, below the bird),
           light 3 dB noise reduction only where the background is audible (Macaulay's rules
           allow none: declared, archive.nr_db=0 turns it off), the bird's peak to -3 dBFS with
           handling thumps lowered. No notches, no declipping, no click repair.
  listen   light restoration for listening, talks and (declared) xeno-canto uploads: declipping,
           click repair, adaptive low-cut 100-500 Hz, high-cut above the bird, band-cuts on steady
           insect tones, local low-cut on handling bursts, light noise reduction (6 dB), level.

Usage (the input file is only read):
  uv run --with numpy --with scipy --with soundfile --with noisereduce \
      python cleanup.py analyze IN.wav [--species NAME] [--profile listen]
  uv run --with numpy --with scipy --with soundfile --with noisereduce \
      python cleanup.py clean IN.wav OUT.wav [--species NAME] [--profile listen|archive]
                          [--set key=value ...] [--report OUT.json]

--species defaults to the file name; species words in it select the low-voiced presets
(owls, doves, bitterns, ...; see SPECIES_GROUPS). --set overrides any key of PROFILES[profile],
e.g. --set nr_db=5 --set hp=150 --set notch=0.

Terminology: "low-cut" = high-pass filter (removes what is BELOW the cut-off: rumble, wind,
handling). "high-cut" = low-pass filter (removes what is ABOVE: hiss, insects above the bird).
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import soundfile as sf
from scipy import linalg, ndimage, signal

# ---------------------------------------------------------------------------------------------
# Settings. Every key can be overridden with --set key=value (or overrides in review.py).
# ---------------------------------------------------------------------------------------------
COMMON = dict(
    # detection
    nfft=2048,               # STFT size for detection (46 ms at 44.1 kHz)
    hop=512,                 # STFT hop for detection
    snr_db=6.0,              # bird band = frequencies where events are this much above background
    band_rel_db=45.0,        # ... and within this many dB of the strongest event frequency
    event_frac=0.15,         # loudest fraction of frames (whitened) used as "events"
    handling_db=18.0,        # handling burst: low band this much above its median ...
    handling_ratio_db=6.0,   # ... and this much stronger relative to the bird band than usual
    handling_tonal_db=14.0,  # ... and not tonal (owl hoots are tonal, thumps are not)
    handling_min_rel_db=-10.0,  # ... and not far below the bird band in that frame (audible)
    click_k=12.0,            # click: AR residual above k robust sigmas ...
    click_max_ms=3.0,        # ... lasting at most this long
    click_max_rate=2.0,      # more clicks per second than this = a sound type (insects, rain): leave
    tone_db=10.0,            # steady tone: this much above the local background floor ...
    tone_steady=0.8,         # ... present in at least this fraction of frames
    tone_max_bw=700.0,       # ... and narrower than this (Hz)
    notch_in_band=0,         # 1 = also cut steady tones that sit inside the bird band (gently)
    notch_in_band_max_db=10.0,
    # trimming of handling at the ends (never more than trim_max_s / trim_max_frac)
    trim=1, trim_gap_s=0.25, trim_margin_s=0.1, trim_max_s=4.0, trim_max_frac=0.25,
    trim_s=None,             # manual [start, end] in seconds; overrides the automatic trim
    # suggested trim around the target bird (suggest_trim): a note rises this much above the other
    # frequencies; notes closer than trim_join_s are one passage; background kept on each side
    note_db=9.0, note_min_hz=800.0, noisy_db=8.0, trim_join_s=5.0, trim_pad_s=1.5,
    fade_s=0.03,
    quiet_s=(),              # manual [[start, end], ...] in seconds: noises lowered to the background
    # noise profile for noise reduction: the quietest stretches of this length
    profile_s=1.0, profile_n=3,
    max_gain_db=40.0,
    # low-cut: when wind/rumble is strong, the cut-off may go higher (still below the bird)
    hp_wind_db=15.0,         # low band (20-150 Hz) this much denser than the bird band = wind ...
    hp_wind_max=1000.0,      # ... then the low-cut may go up to this (never above bird / hp_margin)
    # noise reduction only where the background is audible next to the bird
    nr_need_db=99.0,         # apply NR only if events are less than this many dB above background
    # level: set by the bird (handling, clicks excluded); thumps above level_ceil_db are lowered
    level_ceil_db=-1.0,
    bg_max_db=-24.0,         # if the background would sit above this (dBFS RMS) after levelling ...
    bg_max_cut_db=6.0,       # ... lower the target by up to this much
)

PROFILES = {
    "archive": dict(
        COMMON,
        declip=0, declick=0, handling_fix=0, notch=0,
        nr_db=3.0, nr_passes=1, nr_need_db=25.0,   # light, and only where the background is audible
        nr_std=1.5, nr_freq_smooth_hz=300, nr_time_smooth_ms=60, nr_artifact_db=1.5,
        hp="auto",            # "auto", a number in Hz, or 0 for none
        hp_need_db=10.0,      # low-cut only if the band below the bird is this much above the bird band
        hp_min=100.0, hp_max=500.0, hp_default=0.0, hp_order=2,   # 2 -> 24 dB/octave
        lp=0,                 # never high-cut an archive file
        target_db=-3.0, target="peak", limiter=0,
    ),
    "listen": dict(
        COMMON,
        declip=1, declip_frac=0.88, declip_iters=80,
        declip_force=0,       # 1 = declip above declip_frac x peak even if nothing is detected, or
                              #     a full-band float file above 0 dBFS shows no converter edge
        declick=1, handling_fix=1, notch=1, nr_db=6.0, nr_passes=1,
        nr_strong_db=9.0, nr_strong_below=15.0,   # bird less than 15 dB over the hiss: 9 dB if clean
        nr_std=1.5, nr_freq_smooth_hz=300, nr_time_smooth_ms=60,
        nr_artifact_db=1.5,   # stop (or refuse a 2nd pass) when background "graininess" grows more
        hp="auto", hp_need_db=-99.0,
        hp_min=100.0, hp_max=500.0, hp_default=250.0, hp_order=2,  # 2 -> 24 dB/octave
        hp_margin=1.5,        # cut-off at least this factor below the bird's lowest frequency
        lp="auto",            # "auto", a number in Hz, or 0 for none
        lp_margin=1.25, lp_min=8000.0, lp_edge_min=7000.0,   # never lower: a high-cut near the song dulls its harmonics
        handling_hp_max=1000.0,
        target_db=-3.0, target="q99.95", limiter=1,
    ),
}
PROFILES["archive"]["hp_margin"] = 1.5

# Low-voiced groups: the low-cut never goes above `cap` Hz for them, and the handling detector
# looks below `lf_top` Hz only. Matched (case-insensitive) against --species or the file name.
SPECIES_GROUPS = [
    ("owls", r"\bowls?\b|owlet|strix|bubo|megascops|glaucidium|screech|boobook", 100, 80),
    ("doves and pigeons", r"\bdoves?\b|pigeon|columb|patagioenas|leptotila|zenaida|ground.?dove", 100, 80),
    ("bitterns and herons", r"bittern|heron|egret|botaurus|ixobrychus|ardea|nycticorax|crowned night", 100, 80),
    ("cracids, tinamous, grouse", r"chachalaca|chacalaca|\bguan\b|curassow|tinamou|grouse|capercaillie|ptarmigan|quail", 100, 80),
    ("large non-passerines", r"crane|bustard|\bemu\b|rhea|cassowary|kiwi|stork|\bibis\b|\bloon\b|cormorant|anhinga|anhunga|swan|goose|eider", 120, 80),
    ("nightjars and potoos", r"potoo|nightjar|poorwill|pa\w{0,2}r\w{0,2}que|whip|nighthawk|frogmouth|nyctidromus|antrostomus", 150, 100),
    ("motmots, cuckoos, toucans, trogons", r"motmot|cuckoo|cuxkoo|coucal|toucan|aracari|trogon|quetzal|\bani\b|roadrunner|hornbill", 200, 120),
]


def species_group(name):
    words = re.sub(r"[\W_\d]+", " ", name or "")       # "06_00_horned_owl" -> " horned owl"
    for label, rx, cap, lf_top in SPECIES_GROUPS:
        if re.search(rx, words, re.I):
            return dict(label=label, cap=cap, lf_top=lf_top)
    return None


def db(p):
    return 10 * np.log10(np.maximum(p, 1e-30))


def runs(mask):
    """Boolean array -> list of (start, stop) index pairs (stop exclusive)."""
    m = np.r_[False, np.asarray(mask, bool), False].astype(np.int8)
    d = np.diff(m)
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))


def frames_to_sec(pairs, hop, sr, nfft):
    c = nfft / 2
    return [[round((a * hop + c - hop / 2) / sr, 3), round((b * hop + c - hop / 2) / sr, 3)] for a, b in pairs]


# ---------------------------------------------------------------------------------------------
# Detection
# ---------------------------------------------------------------------------------------------
def band_edge(P, f, sr):
    """Hard band edge (phone voice path ~7.4 kHz, MP3 ~16 kHz), or None for a full-band file.
    The highest frequency where, in some percentile spectrum (30/50/70/90th over time), the level
    drops >= 20 dB across ~600 Hz and stays down for the next ~3 kHz, AND the background (30th
    percentile) drops too. The last test keeps a loud bird that simply stops at 4 kHz over steady
    hiss from being taken for an edge; looking at several percentiles copes with noise-gated
    phone files (edge visible only in loud frames) and overloaded ones (splatter above the edge in
    loud frames, edge visible in the median)."""
    tot = P.sum(0)
    live = tot > np.median(tot) * 1e-4
    if live.sum() < 10:
        return None
    L = {q: ndimage.uniform_filter1d(db(np.percentile(P[:, live], q, axis=1)), 5) for q in (30, 50, 70, 90)}
    df = f[1] - f[0]
    k, w, far = int(round(300 / df)), int(round(1000 / df)), int(round(3000 / df))
    med = lambda a, i, j: float(np.median(a[max(0, i):max(i + 1, j)]))
    for i in range(len(f) - k - w - 1, k + w, -1):
        if f[i] > 0.9 * sr / 2 or f[i] < 2000:
            continue
        drops = {q: med(Lq, i - k - w, i - k) - med(Lq, i + k, i + k + w) for q, Lq in L.items()}
        q = max(drops, key=drops.get)
        if drops[q] < 20 or drops[30] < 4:
            continue
        Lq = L[q]
        above = med(Lq, i + k, i + k + w)
        below = med(Lq, i - k - w, i - k)
        # something broad and comparable to the content lives just above: not an edge
        # (narrow whines, aliasing and weak bumps 30 dB under the content are ignored)
        rise = ndimage.median_filter(Lq[i + k:min(len(f), i + far)], int(400 / df) | 1).max()
        if rise > above + 8 and rise > below - 30:
            continue
        # the highest passing frequency can sit on the upper shoulder: take the steepest point
        # within 1.5 kHz below it
        cand = range(max(k + w + 1, i - int(1500 / df)), i + 1)
        i = max(cand, key=lambda m: med(Lq, m - k - w, m - k) - med(Lq, m + k, m + k + w))
        below, above = med(Lq, i - k - w, i - k), med(Lq, i + k, i + k + w)
        j0 = i - k - w + int(np.argmax(Lq[i - k - w:] < (below + above) / 2))
        j = j0 + int(np.argmax(Lq[j0:] < above + 3))               # where the floor starts
        return float(round(f[j] / 100) * 100)
    return None


def detect_clipping(x, sr, frac, force=False):
    """Over-full-scale (float) or flat-topped (hard clipped) samples. A soft limiter's rounded tops
    after the file was rescaled below 0 dBFS show neither: `force` (setting declip_force=1) then
    treats every sample above frac x peak as clipped."""
    a = np.abs(x)
    peak = float(a.max()) if len(a) else 0.0
    n_over = int(np.sum(a > 1.0))
    out = dict(peak_db=round(20 * np.log10(peak + 1e-12), 2),
               over_fs_pct=round(100 * n_over / max(len(a), 1), 3), kind=None, thr=None, n=0)
    if n_over >= 20:
        out.update(kind="over full scale", thr=frac * peak)
    else:
        top = a >= 0.995 * peak
        flat = [(s, e) for s, e in runs(top) if e - s >= 3]
        if sum(e - s for s, e in flat) >= 10 and len(flat) >= 3 and peak > 0.05:
            out.update(kind="flat tops (hard clipping)", thr=0.99 * peak)
        elif force and peak > 0.05:
            out.update(kind="rounded tops (set by hand)", thr=frac * peak)
    if out["thr"] is not None:
        out["n"] = int(np.sum(a > out["thr"]))
    return out


def lpc(seg, order):
    r = signal.correlate(seg, seg, "full", method="fft")[len(seg) - 1:len(seg) + order]
    if r[0] <= 0:
        return None
    r[0] *= 1.0 + 1e-6
    try:
        return linalg.solve_toeplitz(r[:order], r[1:order + 1])
    except (linalg.LinAlgError, ValueError):
        return None


def detect_clicks(x, sr, p, order=24):
    """Short broadband transients that an AR model cannot predict (classic declicker)."""
    blk, hop = 2048, 1024
    e = np.zeros_like(x)
    win = np.hanning(blk)
    for s in range(0, max(1, len(x) - blk), hop):
        seg = x[s:s + blk]
        if len(seg) < blk:
            break
        a = lpc(seg * win, order)
        if a is None:
            continue
        res = signal.lfilter(np.r_[1.0, -a], [1.0], seg)
        lo = s + (0 if s == 0 else hop // 2)
        hi = s + blk - hop // 2
        e[lo:hi] = res[lo - s:hi - s]
    # robust local sigma per 1024-sample block, smoothed over ~0.25 s
    nb = len(e) // hop
    if nb < 4:
        return [], 0
    mad = np.median(np.abs(e[:nb * hop].reshape(nb, hop)), axis=1)
    mad = ndimage.median_filter(mad, 11)
    sig = np.repeat(np.maximum(mad, 1e-12) * 1.4826, hop)
    sig = np.r_[sig, np.full(len(e) - len(sig), sig[-1])]
    hot = np.abs(e) > p["click_k"] * sig
    gap = int(0.0005 * sr)
    hot = ndimage.binary_closing(hot, np.ones(gap + 1, bool))
    pad = int(0.0003 * sr) + 1
    maxlen = int(p["click_max_ms"] / 1000 * sr)
    clicks = []
    for a, b in runs(hot):
        if b - a > maxlen:
            continue
        clicks.append((max(0, a - pad), min(len(x), b + pad)))
    rate = len(clicks) / max(len(x) / sr, 1e-9)
    return clicks, rate


def stft_power(x, sr, nfft, hop):
    f, t, Z = signal.stft(x, sr, nperseg=nfft, noverlap=nfft - hop, boundary=None, padded=False)
    return f, t, np.abs(Z) ** 2


def bandsum(P, f, lo, hi):
    k = (f >= lo) & (f < hi)
    return P[k].sum(0) if k.any() else np.zeros(P.shape[1])


def peakiness(P, f, lo, hi):
    k = (f >= lo) & (f < hi)
    q = P[k]
    return db(q.max(0)) - db(q.mean(0))


def handling_frames(P, f, lf_top, bird_lo, bird_hi, p, valid):
    LF = db(bandsum(P, f, 20, lf_top))
    BI = db(bandsum(P, f, bird_lo, bird_hi))
    ratio = LF - BI
    ton = peakiness(P, f, 40, max(lf_top * 4, 600))
    ref = valid if valid.sum() > 10 else np.ones_like(valid)
    h = ((LF > np.median(LF[ref]) + p["handling_db"])
         & (ratio > np.median(ratio[ref]) + p["handling_ratio_db"])
         & (ratio > p["handling_min_rel_db"])
         & (ton < p["handling_tonal_db"]))
    return ndimage.binary_dilation(h, np.ones(3, bool))


def event_band(P, f, valid, p, fmax):
    """Event-vs-background spectrum: which frequencies carry sounds above the steady background."""
    sel = valid & (P.sum(0) > 0)
    if sel.sum() < 20:
        return None
    k = (f >= 150) & (f <= fmax)
    B0 = np.percentile(P[:, sel], 20, axis=1) + 1e-30
    Ps = ndimage.uniform_filter1d(P, 5, axis=0)
    excess = np.clip(db(Ps[k]) - db(B0[k])[:, None] - 6, 0, None).sum(0)
    score = np.where(sel, excess, -1)
    order = np.argsort(score[sel])
    n = sel.sum()
    idx = np.flatnonzero(sel)[order]
    ev = idx[-max(5, int(p["event_frac"] * n)):]
    bg = idx[:max(10, int(0.4 * n))]
    if np.median(score[ev]) <= 0:
        return dict(found=False, ev=ev, bg=bg)
    Se = ndimage.uniform_filter1d(P[:, ev].mean(1), 7)
    Sb = ndimage.uniform_filter1d(P[:, bg].mean(1), 7)
    snr = db(Se) - db(Sb)
    added = db(np.maximum(Se - Sb, 1e-30))
    rng = (f >= 80) & (f <= fmax)
    good = (snr > p["snr_db"]) & rng & (added > added[rng].max() - p["band_rel_db"])
    df = f[1] - f[0]
    good = ndimage.binary_opening(good, np.ones(max(1, int(100 / df)), bool))
    if not good.any():
        return dict(found=False, ev=ev, bg=bg, snr=snr, Sb=Sb)
    lo, hi = f[np.flatnonzero(good)[0]], f[np.flatnonzero(good)[-1]]
    return dict(found=True, lo=float(lo), hi=float(hi), ev=ev, bg=bg, snr=snr, Sb=Sb, good=good)


def steady_tones(P, f, band, valid, p, lo_hz, hi_hz):
    """Narrow, steady peaks of the background spectrum (crickets, cicadas, frogs, engines)."""
    if band is None or "Sb" not in band:
        return []
    Sb = db(band["Sb"])
    df = f[1] - f[0]
    floor = ndimage.median_filter(Sb, max(3, int(1200 / df)) | 1)
    prom = Sb - floor
    pk, props = signal.find_peaks(prom, prominence=p["tone_db"], width=(1, p["tone_max_bw"] / df),
                                  rel_height=0.5)
    out = []
    sel = np.flatnonzero(valid)
    for i, k in enumerate(pk):
        f0 = float(f[k])
        if f0 < lo_hz or f0 > hi_hz:
            continue
        bw = max(40.0, float(props["widths"][i] * df))
        kb = (f >= f0 - bw / 2) & (f <= f0 + bw / 2)
        fl = 10 ** (floor[kb] / 10)
        lev = P[kb][:, sel].sum(0)
        steady = float(np.mean(lev > 2 * fl.sum()))      # > +3 dB over the floor
        if steady < p["tone_steady"]:
            continue
        in_bird = bool(band.get("good") is not None and band["good"][kb].mean() > 0.5)
        out.append(dict(f0=round(f0), bw=round(bw), prom_db=round(float(prom[k]), 1),
                        steady=round(steady, 2), in_bird_band=in_bird,
                        depth_db=round(min(24.0, float(prom[k]) + 3), 1)))
    return out


def quiet_stretches(P, f, t, valid, lo, hi, sr, hop, p):
    E = bandsum(P, f, lo, hi)
    K = max(1, int(p["profile_s"] * sr / hop))
    if len(E) <= K:
        return [[0.0, round(len(E) * hop / sr, 3)]]
    w = np.convolve(E, np.ones(K), "valid")
    ok = np.convolve(valid.astype(float), np.ones(K), "valid") >= K - 0.5
    cand = np.where(ok, w, np.inf)
    if not np.isfinite(cand).any():
        cand = w.copy()
    out = []
    for _ in range(p["profile_n"]):
        k = int(np.argmin(cand))
        if not np.isfinite(cand[k]):
            break
        a = max(0.0, float(t[k] - hop / sr / 2))
        out.append([round(a, 3), round(a + p["profile_s"], 3)])
        cand[max(0, k - K):k + K] = np.inf
    return sorted(out)


def analyze(x, sr, species=None, profile="listen", overrides=None):
    """Return a report dict (JSON-safe) plus private arrays under key '_'."""
    p = dict(PROFILES[profile])
    p.update(overrides or {})
    mono = x.mean(1) if x.ndim > 1 else x
    mono = mono - mono.mean()
    dur = len(mono) / sr
    R = dict(profile=profile, sr=sr, dur=round(dur, 3), channels=1 if x.ndim == 1 else x.shape[1])
    grp = species_group(species)
    R["species"] = species
    R["species_group"] = grp["label"] if grp else None

    nz = np.flatnonzero(np.abs(mono) > 1e-7)
    R["lead_silence_s"] = round(float(nz[0] / sr), 3) if len(nz) else 0.0
    R["tail_silence_s"] = round(float((len(mono) - 1 - nz[-1]) / sr), 3) if len(nz) else 0.0

    clip = detect_clipping(x.mean(1) if x.ndim > 1 else x, sr, p.get("declip_frac", 0.88),
                           force=bool(p.get("declip_force")))
    R["clipping"] = {k: v for k, v in clip.items() if k != "thr"}

    nfft, hop = p["nfft"], p["hop"]
    f, t, P = stft_power(mono, sr, nfft, hop)
    edge = band_edge(P, f, sr)
    R["band_edge"] = edge
    top = edge or 0.45 * sr

    tot = P.sum(0)
    dead = tot < np.median(tot) * 1e-4
    clipf = np.zeros(len(t), bool)
    if clip["thr"] is not None:
        cs = np.abs(mono) > clip["thr"]
        idx = np.flatnonzero(cs)
        fi = np.clip(((idx - nfft / 2) / hop).round().astype(int), 0, len(t) - 1)
        clipf[fi] = True
        clipf = ndimage.binary_dilation(clipf, np.ones(5, bool))
    R["clip_regions"] = frames_to_sec(runs(clipf), hop, sr, nfft)

    clicks, rate = detect_clicks(mono, sr, p)
    if clip["thr"] is not None:          # residual spikes at clipped peaks are clipping, not clicks
        near = ndimage.binary_dilation(np.abs(mono) > clip["thr"], np.ones(int(0.005 * sr), bool))
        clicks = [(a, b) for a, b in clicks if not near[a:b].any()]
        rate = len(clicks) / max(dur, 1e-9)
    R["click_rate_per_s"] = round(rate, 2)
    if rate > p["click_max_rate"]:
        R["clicks_note"] = "many short transients (insects, rain, bill snaps?): left alone"
        clicks = []
    R["clicks"] = [[round(a / sr, 4), round(b / sr, 4)] for a, b in clicks]
    clickf = np.zeros(len(t), bool)
    for a, b in clicks:
        clickf[np.clip(int((a - nfft / 2) / hop), 0, len(t) - 1):np.clip(int((b + nfft / 2) / hop) + 1, 0, len(t))] = True

    # handling, pass 1 with the species prior
    prior_lo = (grp["cap"] * 1.5) if grp else 1000.0
    lf_top = grp["lf_top"] if grp else 150.0
    valid0 = ~dead & ~clipf & ~clickf
    h1 = handling_frames(P, f, lf_top, prior_lo, min(top, 12000), p, valid0)
    lfr = db(bandsum(P, f, 20, lf_top)) - db(bandsum(P, f, prior_lo, min(top, 12000)))
    gust = lfr > np.median(lfr[valid0] if valid0.any() else lfr) + p["handling_ratio_db"]
    band = event_band(P, f, valid0 & ~h1 & ~gust, p, min(top, 16000))
    if band and band.get("found"):
        R["bird_band"] = [round(band["lo"]), round(band["hi"])]
        lf_top2 = float(np.clip(band["lo"] / 1.5, 60, lf_top))
        h = handling_frames(P, f, lf_top2, max(band["lo"], 150), band["hi"], p, valid0)
    else:
        R["bird_band"] = None
        h = h1
    R["handling"] = frames_to_sec(runs(h), hop, sr, nfft)
    if band and band.get("found"):
        Se = P[:, band["ev"]].mean(1)
        R["event_bg_db"] = round(float(db(Se[band["good"]].sum()) - db(band["Sb"][band["good"]].sum())), 1)
    else:
        R["event_bg_db"] = None
    lf = bandsum(P, f, 20, 200)
    R["lowfreq_pct"] = round(float(100 * lf.sum() / max(tot.sum(), 1e-30)), 1)

    # ---- filter decisions
    lo = band["lo"] if band and band.get("found") else None
    hi = band["hi"] if band and band.get("found") else None
    # wind / rumble: density of 20-150 Hz against the bird band (dB per Hz), outside handling
    okf = ~dead & ~h
    blo, bhi = (lo or 1000), (hi or min(top, 10000))
    dens_lf = bandsum(P, f, 20, 150)[okf].mean() / 130
    dens_bird = bandsum(P, f, blo, bhi)[okf].mean() / max(bhi - blo, 1)
    R["wind_db"] = round(float(db(dens_lf) - db(dens_bird)), 1)
    hp_max = p["hp_max"]
    if R["wind_db"] >= p["hp_wind_db"]:
        hp_max = max(hp_max, p["hp_wind_max"])
    cap = min(hp_max, grp["cap"]) if grp else hp_max
    hp = p["hp"]
    why = "set by hand"
    if hp == "auto":
        if lo is not None:
            hp = min(cap, lo / p["hp_margin"])
            why = f"bird band starts at {lo:.0f} Hz"
            if grp and hp >= grp["cap"] and lo / p["hp_margin"] > grp["cap"]:
                why += f"; kept at {grp['cap']:.0f} Hz for {grp['label']} (low notes)"
            elif hp_max > p["hp_max"] and lo / p["hp_margin"] > p["hp_max"]:
                why += f"; strong wind/rumble ({R['wind_db']:+.0f} dB): cut-off allowed above {p['hp_max']:.0f} Hz"
        else:
            hp = min(cap, p["hp_default"])
            why = "bird band not measurable: default"
        hp = max(p["hp_min"], hp) if hp > 0 else 0.0
        if hp and p["hp_need_db"] > -90:
            # archive: only when the band below the bird is loud relative to the bird band
            below = db(bandsum(P, f, 20, hp)[~dead].mean() / max(hp - 20, 1))
            above = db(bandsum(P, f, lo or 1000, hi or min(top, 10000))[~dead].mean()
                       / max((hi or min(top, 10000)) - (lo or 1000), 1))
            R["lowfreq_excess_db"] = round(float(below - above), 1)
            if below - above < p["hp_need_db"]:
                hp, why = 0.0, "no strong low-frequency noise: no low-cut needed"
    hp = float(round(float(hp) / 10) * 10) if hp else 0.0
    R["hp"] = dict(hz=hp, order=p["hp_order"], slope_db_oct=12 * p["hp_order"], why=why)

    lp = p["lp"]
    lwhy = "set by hand"
    if lp == "auto":
        # a codec edge (7.4 kHz call mode, ~16 kHz MP3) may set the cut; a lower "edge" is a noise
        # gate or a quiet file with nothing above the bird, and must not pull the cut below lp_min
        edge = edge if edge and edge >= p["lp_edge_min"] else None
        lim = edge or sr / 2
        if hi is not None:
            cand = max(p["lp_min"], hi * p["lp_margin"], hi + 500)
            if cand < 0.85 * lim:
                lp, lwhy = cand, f"bird band ends at {hi:.0f} Hz"
            elif edge:
                lp, lwhy = edge, "band edge of the recording (removes distortion splatter above it)"
            else:
                lp, lwhy = 0.0, "bird band reaches the top: no high-cut"
        else:
            lp, lwhy = (edge, "band edge") if edge else (0.0, "bird band not measurable: no high-cut")
    lp = float(round(float(lp) / 100) * 100) if lp else 0.0
    R["lp"] = dict(hz=lp, order=4, slope_db_oct=48, why=lwhy)

    # handling fix: local low-cut during bursts, never into the bird band
    hh = p.get("handling_hp_max", 1000.0)
    if lo is not None:
        hh = min(hh, lo / p["hp_margin"])
    R["handling_hp"] = float(round(max(hh, hp or 0, 100) / 10) * 10)

    # tones between the filters
    tl = hp or 80
    th = (lp or top) * 0.97
    R["tones"] = steady_tones(P, f, band, ~dead & ~h & ~clickf, p, tl, th) if band else []

    # trim: clusters of handling/dead frames touching each end
    bad = h | dead
    R["trim"] = [0.0, round(dur, 3)]
    if p["trim"]:
        hop_s = hop / sr
        gap = max(1, int(p["trim_gap_s"] / hop_s))
        lim = max(1, int(min(p["trim_max_s"], p["trim_max_frac"] * dur) / hop_s))

        def edge_cluster(b):
            last = -1
            for i in range(min(len(b), lim)):
                if b[i]:
                    last = i
                elif i - last > gap:
                    break
            return last + 1
        ns, ne = edge_cluster(bad), edge_cluster(bad[::-1])
        t0 = R["lead_silence_s"]
        if ns:
            t0 = max(t0, float(t[ns - 1] + hop_s / 2 + p["trim_margin_s"]))
        t1 = dur - R["tail_silence_s"]
        if ne:
            t1 = min(t1, float(t[len(t) - ne] - hop_s / 2 - p["trim_margin_s"]))
        if t1 - t0 > 1.0:
            R["trim"] = [round(t0, 3), round(t1, 3)]
    if p.get("trim_s"):                  # manual [start, end] in seconds (from review feedback)
        a, b = (float(v) for v in p["trim_s"])
        a, b = max(0.0, a), min(dur, b if b > 0 else dur)
        if b - a > 0.5:
            R["trim"] = [round(a, 3), round(b, 3)]

    # noise profile: quietest stretches inside the kept part, in the band left after filtering
    keep = (t >= R["trim"][0]) & (t <= R["trim"][1])
    R["noise_profile"] = quiet_stretches(P, f, t, keep & ~dead & ~h & ~clickf & ~clipf,
                                         hp or 100, lp or top, sr, hop, p)
    R["_"] = dict(f=f, t=t, P=P, ev=band["ev"] if band else None, bg=band["bg"] if band else None,
                  clicks=clicks, clip_thr=clip["thr"], handling=h, params=p)
    return R


def suggest_trim(R):
    """[start, end] in seconds around the best passage of the most prominent bird: the one with most
    of its strong notes, plus up to trim_pad_s of background on each side.

    A note stands out at a few frequencies, so what rises at all frequencies at once (thumps, wind,
    cloth) is subtracted. The target bird is the frequency band whose notes stand out most. Voices below note_min_hz are
    only considered for the low-voiced species groups."""
    p, f, t, P, h = (R["_"][k] for k in ("params", "f", "t", "P", "handling"))
    if p.get("trim_s"):
        return R["trim"]
    k = (f >= (150 if R["species_group"] else p["note_min_hz"])) & (f <= min(12000, R["band_edge"] or 12000))
    L = db(ndimage.uniform_filter(P[k], (3, 3)) + 1e-30)
    fk = f[k]
    keep = (t >= R["trim"][0]) & (t <= R["trim"][1])
    floor = np.percentile(L[:, keep], 30, axis=1)[:, None]
    rise = L - floor
    wide = np.percentile(rise, 75, axis=0)                      # rises everywhere: not a note
    note = np.clip(rise - wide - p["note_db"], 0, None)
    note[:, h | ~keep] = 0
    if not note.any():
        return R["trim"]
    # target band: where the notes stand out most, one octave around that frequency
    centre = fk[np.argmax(ndimage.gaussian_filter1d((note ** 2).sum(1), 200 / (f[1] - f[0])))]
    act = note[(fk > centre / 1.41) & (fk < centre * 1.41)].max(0)
    hop_s = t[1] - t[0]
    on = ndimage.binary_opening(act > 0.4 * np.percentile(act[act > 0], 95), np.ones(3, bool))   # strong notes
    if not on.any():
        return R["trim"]
    # a passage: notes less than trim_join_s apart, not across half a second of loud noise
    noisy = ndimage.binary_opening(wide > np.median(wide[keep]) + p["noisy_db"], np.ones(int(0.5 / hop_s), bool))
    for a, b in runs(noisy):
        if on[a:b].mean() > 0.2:                                # the bird itself is that loud
            noisy[a:b] = False
    on &= ~noisy
    idx = np.flatnonzero(on)
    if not len(idx):
        return R["trim"]
    new = [bool(noisy[a:b].any() or (b - a) * hop_s > p["trim_join_s"]) for a, b in zip(idx, idx[1:])]
    parts = np.split(idx, np.flatnonzero(new) + 1)
    best = max(parts, key=lambda q: act[q].sum() * max(0.1, 1 - 4 * h[q[0]:q[-1] + 1].mean()))   # few thumps
    a, b = best[0], best[-1]
    pad = int(p["trim_pad_s"] / hop_s)
    stop = noisy | ~keep
    while a > 0 and not stop[a - 1] and best[0] - a < pad:
        a -= 1
    while b < len(t) - 1 and not stop[b + 1] and b - best[-1] < pad:
        b += 1
    R["target_hz"] = round(float(centre))
    return [round(float(max(t[a], R["trim"][0])), 2), round(float(min(t[b], R["trim"][1])), 2)]


# ---------------------------------------------------------------------------------------------
# Repair
# ---------------------------------------------------------------------------------------------
def declip(x, sr, thr, limit_hz, iters, pad=1024):
    """Consistent declipping: samples above `thr` are unknown; iterate a band-limit projection
    while keeping the good samples fixed and the clipped ones at least as large as recorded.
    Only sensible when the content is band-limited well below Nyquist (phone voice path)."""
    a = np.abs(x)
    u_all = a > thr
    if not u_all.any():
        return x, 0
    idx = np.flatnonzero(u_all)
    br = np.flatnonzero(np.diff(idx) > 2 * pad)
    starts = np.r_[idx[0], idx[br + 1]] - pad
    ends = np.r_[idx[br], idx[-1]] + pad
    y = x.copy()
    for s, e in zip(starts, ends):
        s, e = max(int(s), 0), min(int(e), len(x))
        seg, u = x[s:e], u_all[s:e]
        n = e - s
        nfft = int(2 ** np.ceil(np.log2(n + 2 * pad)))
        keep = np.fft.rfftfreq(nfft, 1 / sr) <= limit_hz
        z = seg.copy()
        for _ in range(iters):
            Z = np.fft.rfft(z, nfft)
            Z[~keep] = 0
            z = np.fft.irfft(Z, nfft)[:n]
            z[~u] = seg[~u]
            z[u] = np.sign(seg[u]) * np.maximum(np.abs(z[u]), np.abs(seg[u]))
        if np.abs(z).max() <= 4 * thr:        # a peak restored to > +12 dB is not trusted
            y[s:e] = z
        else:
            u_all[s:e] = False
    return y, int(u_all.sum())


def ar_interpolate(x, a, b, order=32, ctx=512):
    """Least-squares AR interpolation of x[a:b] from the samples around it (Janssen et al. 1986):
    the missing samples are chosen to minimise the AR prediction error over the whole stretch."""
    s, e = max(0, a - ctx), min(len(x), b + ctx)
    seg = x[s:e]
    left, right = seg[:a - s], seg[b - s:]
    if min(len(left), len(right)) < 4 * order:       # needs context on both sides
        return False
    r = np.zeros(order + 1)
    for part in (left, right):
        if len(part) > order:
            c = signal.correlate(part, part, "full", method="fft")
            r += c[len(part) - 1:len(part) + order]
    if r[0] <= 0:
        return False
    r[0] *= 1 + 1e-4
    try:
        coef = linalg.solve_toeplitz(r[:order], r[1:order + 1])
    except (linalg.LinAlgError, ValueError):
        return False
    h = np.r_[1.0, -coef]
    n, rows = len(seg), len(seg) - order
    uidx = np.arange(a - s, b - s)
    known = seg.copy()
    known[uidx] = 0.0
    rhs = -np.convolve(known, h, "valid")          # prediction error of the known part
    Au = np.zeros((rows, len(uidx)))
    cols = np.arange(len(uidx))
    for i in range(order + 1):
        r_ = uidx - order + i
        ok = (r_ >= 0) & (r_ < rows)
        Au[r_[ok], cols[ok]] = h[i]
    sol, *_ = np.linalg.lstsq(Au, rhs, rcond=None)
    if not np.all(np.isfinite(sol)) or np.abs(sol).max() > 2 * np.abs(np.r_[left, right]).max():
        return False                                  # unstable model: leave the click alone
    x[a:b] = sol
    return True


def zp(sos, x):
    return signal.sosfiltfilt(sos, x)


def band_cut(x, sr, f0, bw, depth_db):
    """Zero-phase bell cut: x minus part of its band-pass. Gain at f0 = -depth_db."""
    lo, hi = max(20.0, f0 - bw / 2), min(sr / 2 * 0.999, f0 + bw / 2)
    sos = signal.butter(2, [lo, hi], "bandpass", fs=sr, output="sos")
    g = 10 ** (-depth_db / 20)
    return x - (1 - g) * zp(sos, x)


def quiet_noise(y, sr, a, b, ctx=1.0, n=512):
    """Lower a noise between a and b (s), frequency by frequency, to the level of the second on each
    side. Only lowers; nothing is cut or filled in."""
    i0, i1 = max(0, int((a - ctx) * sr)), min(len(y), int((b + ctx) * sr))
    _, t, Z = signal.stft(y[i0:i1], sr, nperseg=n, noverlap=n * 3 // 4)
    t = t + i0 / sr
    inside = (t > a - n / 2 / sr) & (t < b + n / 2 / sr)
    A = np.abs(Z)
    ref = np.median(A[:, ~inside], axis=1)[:, None]
    Z[:, inside] *= np.minimum(1, ref / (A[:, inside] + 1e-12))
    z = signal.istft(Z, sr, nperseg=n, noverlap=n * 3 // 4)[1][:i1 - i0]
    j0, j1 = max(0, int((a - n / sr) * sr)), min(len(y), int((b + n / sr) * sr))
    y[j0:j1] = z[j0 - i0:j1 - i0]
    return y


def musical_index(x_before, x_after, sr, frames, lo, hi, nfft=2048, hop=512):
    """Background 'graininess' growth (dB): spread of the log spectrum over time and frequency in
    the background frames. Spectral gating artifacts (musical / watery noise) raise it."""
    if frames is None or len(frames) < 5:
        return None, None
    out = []
    for z in (x_before, x_after):
        f, _, P = stft_power(z, sr, nfft, hop)
        k = (f >= lo) & (f <= hi)
        fr = frames[frames < P.shape[1]]
        L = db(P[k][:, fr])
        out.append((np.std(L - L.mean(1, keepdims=True)), np.mean(L)))
    return round(float(out[1][0] - out[0][0]), 2), round(float(out[1][1] - out[0][1]), 2)


def soft_limit(y, knee=0.8, ceil=0.98):
    a = np.abs(y)
    m = a > knee
    y[m] = np.sign(y[m]) * (knee + (ceil - knee) * np.tanh((a[m] - knee) / (ceil - knee)))
    return y


def clean(x, sr, R):
    """Apply the decisions in report R (from analyze) to x (samples x channels or 1-D)."""
    import noisereduce as nr

    p = R["_"]["params"]
    one = x.ndim == 1
    X = x[:, None] if one else x
    X = X - X.mean(0)
    Y = np.empty_like(X)
    done = []
    f, t = R["_"]["f"], R["_"]["t"]
    hop, nfft = p["hop"], p["nfft"]
    lo_b, hi_b = (R["bird_band"] or [None, None])
    edge = R["band_edge"]
    for c in range(X.shape[1]):
        y = X[:, c].copy()
        kind = R["clipping"]["kind"]
        if p.get("declip") and kind and (edge or not kind.startswith("over") or p.get("declip_force")):
            # needs room above the content: a chain edge (phone voice path), or else the bird band.
            # An edge at >= 0.4 x sr is the converter's own anti-alias filter (a full-band file
            # overloaded before the converter): it leaves no room, so the bird band sets the limit.
            room = edge if edge and edge < 0.4 * sr else None
            lim = room or min(0.45 * sr, max(6000.0, (hi_b or 8000) * 1.3))
            y, n = declip(y, sr, R["_"]["clip_thr"], lim, p["declip_iters"])
            if c == 0 and n:
                done.append(f"declipped {n:,} samples (band-limited to {lim / 1000:.1f} kHz)")
        elif c == 0 and kind == "over full scale":
            done.append("peaks above 0 dBFS kept (32-bit float, nothing lost) and brought down by the level step")
        if p.get("declick") and R["_"]["clicks"]:
            ok = sum(bool(ar_interpolate(y, a, b)) for a, b in R["_"]["clicks"])
            if c == 0 and ok:
                done.append(f"repaired {ok} click{'s' if ok > 1 else ''} (AR interpolation, a few ms each)")
        if R["hp"]["hz"]:
            y = zp(signal.butter(R["hp"]["order"], R["hp"]["hz"], "highpass", fs=sr, output="sos"), y)
            if c == 0:
                done.append(f"low-cut (high-pass) {R['hp']['hz']:.0f} Hz, {R['hp']['slope_db_oct']} dB/oct")
        if R["lp"]["hz"]:
            sos_lp = signal.butter(4, R["lp"]["hz"], "lowpass", fs=sr, output="sos")
            y = zp(sos_lp, y)
            if c == 0:
                done.append(f"high-cut (low-pass) {R['lp']['hz'] / 1000:.1f} kHz")
        h = R["_"]["handling"]
        inner = (t > R["trim"][0]) & (t < R["trim"][1])
        hin = h & inner
        if p.get("handling_fix") and hin.any() and R["handling_hp"] > 1.3 * (R["hp"]["hz"] or 0):
            ys = zp(signal.butter(3, R["handling_hp"], "highpass", fs=sr, output="sos"), y)
            m = np.convolve(hin.astype(float), np.ones(9) / 9, "same").clip(0, 1)   # ~100 ms fades
            ms = np.interp(np.arange(len(y)), t * sr, m)
            y = (1 - ms) * y + ms * ys
            if c == 0:
                done.append(f"local low-cut {R['handling_hp']:.0f} Hz on {len(runs(hin))} handling bursts")
        if p.get("notch"):
            cut = []
            for tone in R["tones"]:
                if tone["in_bird_band"] and not p["notch_in_band"]:
                    continue
                d = min(tone["depth_db"], p["notch_in_band_max_db"]) if tone["in_bird_band"] else tone["depth_db"]
                y = band_cut(y, sr, tone["f0"], tone["bw"], d)
                cut.append((tone["f0"], d))
                tone["cut_db"] = d
            if c == 0 and cut:
                done.append("band-cut " + ", ".join(f"{f0 / 1000:.2f} kHz -{d:.0f} dB" for f0, d in cut)
                            + " (steady insect/tone)")
        for a, b in p["quiet_s"]:
            y = quiet_noise(y, sr, a, b)
            if c == 0:
                done.append(f"noise at {a:.1f} s lowered to the background level")
        need = R.get("event_bg_db") is None or R["event_bg_db"] < p["nr_need_db"]
        if c == 0 and p.get("nr_db", 0) > 0 and not need:
            R["nr_skipped"] = f"background {R['event_bg_db']:.0f} dB below the bird: no noise reduction needed"
        if p.get("nr_db", 0) > 0 and need and R["noise_profile"]:
            lo_n, hi_n = (R["hp"]["hz"] or 100), (R["lp"]["hz"] or edge or 0.45 * sr)
            bg = R["_"]["bg"]
            passes = []
            nr_db = p["nr_db"]
            strong = p.get("nr_strong_db", 0) > nr_db and R.get("event_bg_db") is not None \
                and R["event_bg_db"] < p.get("nr_strong_below", -99)
            for k in range(int(p.get("nr_passes", 1))):
                noise = np.concatenate([y[int(a * sr):int(b * sr)] for a, b in R["noise_profile"]])
                if k == 0 and strong:
                    prop = 1 - 10 ** (-p["nr_strong_db"] / 20)
                    z = nr.reduce_noise(y=y, sr=sr, y_noise=noise, stationary=True, prop_decrease=prop,
                                        n_fft=2048, n_std_thresh_stationary=p["nr_std"],
                                        freq_mask_smooth_hz=p["nr_freq_smooth_hz"],
                                        time_mask_smooth_ms=p["nr_time_smooth_ms"])
                    mi, dl = musical_index(y, z, sr, bg, lo_n, hi_n)
                    if mi is None or mi <= p["nr_artifact_db"]:
                        nr_db = p["nr_strong_db"]
                        passes.append(dict(pass_=1, kept=True, db=nr_db, graininess_db=mi, bg_change_db=dl))
                        y = z
                        continue
                prop = 1 - 10 ** (-nr_db / 20)
                z = nr.reduce_noise(y=y, sr=sr, y_noise=noise, stationary=True, prop_decrease=prop,
                                    n_fft=2048, n_std_thresh_stationary=p["nr_std"],
                                    freq_mask_smooth_hz=p["nr_freq_smooth_hz"],
                                    time_mask_smooth_ms=p["nr_time_smooth_ms"])
                mi, dl = musical_index(y, z, sr, bg, lo_n, hi_n)
                if k > 0 and mi is not None and mi > p["nr_artifact_db"]:
                    passes.append(dict(pass_=k + 1, kept=False, db=nr_db, graininess_db=mi, bg_change_db=dl))
                    break
                passes.append(dict(pass_=k + 1, kept=True, db=nr_db, graininess_db=mi, bg_change_db=dl))
                y = z
            if c == 0:
                R["nr_passes"] = passes
                kept = sum(q["kept"] for q in passes)
                done.append(f"noise reduction {nr_db:.0f} dB x{kept} (spectral gating, "
                            f"profile from the quietest {p['profile_s']:.0f}-s stretches)")
        Y[:, c] = y

    # trim and fade
    s0, s1 = int(R["trim"][0] * sr), int(R["trim"][1] * sr)
    Y = Y[s0:s1].copy()
    nf = int(p["fade_s"] * sr)
    if len(Y) > 4 * nf and nf > 0:
        ramp = np.sin(np.linspace(0, np.pi / 2, nf)) ** 2
        Y[:nf] *= ramp[:, None]
        Y[-nf:] *= ramp[::-1, None]
    cut = [f"{s:.1f} s at the {w}" for s, w in ((R["trim"][0], "start"), (R["dur"] - R["trim"][1], "end"))
           if s > 0.05]
    if cut:
        done.insert(0, "trimmed " + " and ".join(cut))

    # level: set by the bird, not by handling thumps or clicks
    a = np.abs(Y).max(1)
    n = len(a)
    notbird = np.zeros(n, bool)
    tt = t * sr - s0                                   # frame centres in output samples
    for fr in np.flatnonzero(R["_"]["handling"]):
        i0, i1 = int(tt[fr] - nfft / 2), int(tt[fr] + nfft / 2)
        notbird[max(0, i0):max(0, min(n, i1))] = True
    for a0, b0 in R["_"]["clicks"]:
        notbird[max(0, a0 - s0 - 220):max(0, min(n, b0 - s0 + 220))] = True
    if notbird.all() or (~notbird).sum() < sr * 0.2:
        notbird[:] = False
    ab = a[~notbird]
    ref = np.percentile(ab, 99.95) if p["target"] == "q99.95" else ab.max()
    target = p["target_db"]
    gain = 10 ** (target / 20) / max(ref, 1e-12)
    # loud background: do not push it above bg_max_db (lower the target by at most bg_max_cut_db)
    bgf = [fr for fr in R["_"]["bg"] if 0 <= tt[fr] - nfft / 2 and tt[fr] + nfft / 2 <= n] if R["_"]["bg"] is not None else []
    R["background_dbfs"] = None
    bg_raw = None
    if bgf:
        seg = np.concatenate([Y[int(tt[fr] - nfft / 2):int(tt[fr] + nfft / 2)] for fr in bgf])
        bg_raw = np.sqrt(np.mean(seg ** 2))
        bg_db = 20 * np.log10(bg_raw * gain + 1e-12)
        if bg_db > p["bg_max_db"] + 1.0:          # ignore cuts under 1 dB
            cut_db = min(p["bg_max_cut_db"], bg_db - p["bg_max_db"])
            gain *= 10 ** (-cut_db / 20)
            target -= cut_db
            done_bg = f"target lowered {cut_db:.1f} dB (loud background)"
        else:
            done_bg = None
    else:
        done_bg = None
    gain = min(gain, 10 ** (p["max_gain_db"] / 20))
    if bg_raw is not None:
        R["background_dbfs"] = round(float(20 * np.log10(bg_raw * gain + 1e-12)), 1)
    Y *= gain
    # thumps and clicks that now exceed the ceiling: smooth local gain reduction
    ceil = 10 ** (p["level_ceil_db"] / 20)
    over = (np.abs(Y).max(1) > ceil) & notbird          # only thumps and clicks, never the bird
    tamed = 0
    if over.any():
        need_db = np.where(over, 20 * np.log10(np.abs(Y).max(1) / ceil + 1e-12), 0.0)
        env = ndimage.maximum_filter1d(need_db, int(0.02 * sr))            # hold 20 ms around peaks
        env = ndimage.uniform_filter1d(env, int(0.01 * sr))                # 10 ms ramps
        env = np.maximum(env, need_db)
        Y *= 10 ** (-env / 20)[:, None]
        tamed = len(runs(over))
        R["tamed_max_db"] = round(float(need_db.max()), 1)
    if p.get("limiter"):
        Y = soft_limit(Y)
    elif np.abs(Y).max() > 1:
        Y /= np.abs(Y).max() / 10 ** (-0.1 / 20)
    R["gain_db"] = round(20 * np.log10(gain), 1)
    pk = 20 * np.log10(np.abs(Y).max() + 1e-12)
    what = "bird's peak" if p["target"] == "peak" else "bird's 99.95th percentile"
    excl = " (handling and clicks excluded)" if notbird.any() else ""
    done.append(f"level: {what}{excl} to {target:.0f} dBFS ({R['gain_db']:+.1f} dB, peak {pk:.1f} dBFS)")
    if done_bg:
        done[-1] += f"; {done_bg}"
    if tamed:
        done.append(f"{tamed} handling thump(s)/click(s) lowered by up to {R['tamed_max_db']:.0f} dB "
                    f"to stay below {p['level_ceil_db']:.0f} dBFS")
    R["done"] = done
    R["processing_note"] = processing_note(R)
    return (Y[:, 0] if one else Y), R


def processing_note(R):
    """One-paragraph declaration for media notes (eBird) or Remarks (xeno-canto)."""
    nr_ = "no noise reduction" if not any("noise reduction" in d for d in R["done"]) else None
    parts = [d for d in R["done"]]
    if nr_:
        parts.append(nr_)
    return ("Processing: " + "; ".join(parts) + ". Unedited original kept.").replace("..", ".")


def public(R):
    return {k: v for k, v in R.items() if k != "_"}


def parse_set(items):
    out = {}
    for it in items or []:
        k, _, v = it.partition("=")
        try:
            out[k] = json.loads(v)
        except json.JSONDecodeError:
            out[k] = v
    return out


def run(inp, out=None, species=None, profile="listen", overrides=None, report=None, subtype=None):
    x, sr = sf.read(inp, dtype="float64", always_2d=False)
    species = species or os.path.splitext(os.path.basename(inp))[0]
    R = analyze(x, sr, species, profile, overrides)
    R["file"] = os.path.basename(inp)
    if out:
        y, R = clean(x, sr, R)
        st = subtype or sf.info(inp).subtype
        if os.path.abspath(out) == os.path.abspath(inp):
            raise SystemExit("refusing to overwrite the original")
        sf.write(out, y.astype(np.float32), sr, subtype=st)
        R["output"] = out
        R["subtype"] = st
    if report:
        with open(report, "w") as fh:
            json.dump(public(R), fh, indent=1, default=float)
    return R


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["analyze", "clean"])
    ap.add_argument("inp")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--species")
    ap.add_argument("--profile", default="listen", choices=sorted(PROFILES))
    ap.add_argument("--set", action="append", metavar="KEY=VALUE")
    ap.add_argument("--report")
    ap.add_argument("--subtype", help="output WAV subtype, default = same as input (e.g. FLOAT, PCM_24)")
    a = ap.parse_args(argv)
    if a.cmd == "clean" and not a.out:
        ap.error("clean needs an output path")
    R = run(a.inp, a.out if a.cmd == "clean" else None, a.species, a.profile, parse_set(a.set),
            a.report, a.subtype)
    json.dump(public(R), sys.stdout, indent=1, default=float)
    print()


if __name__ == "__main__":
    main()
