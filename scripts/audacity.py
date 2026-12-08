#!/usr/bin/env python3
"""Audacity side of the skill: manual recipes, macros and live control through mod-script-pipe.

Usage:
  python3 audacity.py recipe REPORT.json [REPORT2.json]   # Markdown steps (Audacity 3.7 menus)
  python3 audacity.py macro REPORT.json OUT.txt           # macro file (import via Tools > Macro Manager)
  python3 audacity.py check                               # is mod-script-pipe reachable?
  python3 audacity.py open FILE [FILE ...]                # import into the running Audacity, spectrogram view
  python3 audacity.py apply REPORT.json [--track N]       # run the report's filters on track N (default 0)

REPORT.json is written by cleanup.py (--report) or review.py (reports/<id>_<profile>.json).
Standard library only. mod-script-pipe must be enabled once: Audacity > Settings > Modules >
mod-script-pipe = Enabled, then restart Audacity.
"""
import json
import os
import re
import sys
import time

ROLLOFF = {6: "dB6", 12: "dB12", 24: "dB24", 36: "dB36", 48: "dB48"}


def _hz(v):
    return f"{v / 1000:.1f} kHz" if v >= 1000 else f"{v:.0f} Hz"


def _nr_db(R, default):
    """dB of the kept noise-reduction pass(es) in a report (6, 9, or an override)."""
    kept = [q["db"] for q in R.get("nr_passes") or [] if q.get("kept")]
    return f"{kept[0]:.0f} dB" + (f" x{len(kept)}" if len(kept) > 1 else "") if kept else f"{default:.0f} dB"


def _peak_db(R, default):
    """Final peak level from the report's level line ('..., peak -2.7 dBFS)')."""
    m = re.search(r"peak (-?\d+(?:\.\d+)?) dBFS", next((d for d in R.get("done", []) if d.startswith("level")), ""))
    return float(m.group(1)) if m else default


def _trim_text(R):
    """'0–2.10 s and 40.00–41.50 s', leaving out an end that is not trimmed."""
    tr, dur = R.get("trim", [0, R.get("dur", 0)]), R.get("dur", 0)
    parts = ([f"0–{tr[0]:.2f} s"] if tr[0] > 0.05 else []) + ([f"{tr[1]:.2f}–{dur:.2f} s"] if dur - tr[1] > 0.05 else [])
    return " and ".join(parts)


def macro_lines(R):
    """Commands that can be parameterised in a macro or through the pipe. Noise Reduction cannot:
    its noise profile is captured interactively (see recipe)."""
    out = []
    if R.get("hp", {}).get("hz"):
        out.append(f'High-passFilter:FREQUENCY="{R["hp"]["hz"]:.0f}" ROLLOFF="{ROLLOFF.get(R["hp"]["slope_db_oct"], "dB24")}"')
    if R.get("lp", {}).get("hz"):
        out.append(f'Low-passFilter:FREQUENCY="{R["lp"]["hz"]:.0f}" ROLLOFF="dB48"')
    if R.get("profile") == "listen":
        for q in R.get("tones", []):
            if "cut_db" not in q:
                continue
            lo, hi = q["f0"] - q["bw"] / 2, q["f0"] + q["bw"] / 2
            out.append(f'FilterCurve:f0="{lo - q["bw"] / 2:.0f}" v0="0" f1="{lo:.0f}" v1="-{q["cut_db"]:.0f}" '
                       f'f2="{hi:.0f}" v2="-{q["cut_db"]:.0f}" f3="{hi + q["bw"] / 2:.0f}" v3="0" '
                       'FilterLength="8191" InterpolateLin="0" InterpolationMethod="B-spline"')
    peak = _peak_db(R, -3.0)
    out.append(f'Normalize:ApplyVolume="1" PeakLevel="{peak:.1f}" RemoveDcOffset="1" StereoIndependent="0"')
    return out


def recipe_markdown(L, A=None):
    """Step-by-step Audacity instructions that reproduce the reports (listen, and archive if given)."""
    s = [f"# Audacity recipe: {L.get('file', '')}", ""]
    s.append("Open the original (File > Import > Audio), switch the track to Spectrogram view "
             "(track menu > Spectrogram), and save the project under a new name. Never overwrite "
             "the original WAV.")
    s.append("")
    if A:
        s += ["## Archive version (eBird / Macaulay Library)", ""]
        n = 1
        if _trim_text(A):
            s.append(f"{n}. Trim: delete {_trim_text(A)} "
                     "(handling noise at the ends). Keep 1–3 s of background before and after the bird.")
            n += 1
        if A.get("hp", {}).get("hz"):
            s.append(f"{n}. Effect > EQ and Filters > High-Pass Filter: Frequency {A['hp']['hz']:.0f} Hz, "
                     f"Rolloff {A['hp']['slope_db_oct']} dB per octave. ({A['hp']['why']})")
            n += 1
        else:
            s.append(f"{n}. No low-cut ({A.get('hp', {}).get('why', '')}).")
            n += 1
        if A.get("nr_passes"):
            a, b = A["noise_profile"][0]
            s.append(f"{n}. Light noise reduction: select {a:.1f}–{b:.1f} s (no bird), Effect > Noise Removal "
                     f"and Repair > Noise Reduction > Get Noise Profile; select all, Noise reduction {_nr_db(A, 3)}, "
                     "Sensitivity 6, Frequency smoothing 6, Reduce. (Macaulay's rules allow none: declare it, "
                     "or skip this step for a strictly compliant file.)")
            n += 1
        lv = next((d for d in A.get("done", []) if d.startswith("level")), "")
        thumps = next((d for d in A.get("done", []) if "lowered by up to" in d), None)
        if thumps:
            s.append(f"{n}. {thumps[0].upper() + thumps[1:]}: select each thump (yellow marks) and "
                     "Effect > Volume and Compression > Amplify with a negative gain, before normalising.")
            n += 1
        tgt = "-3.0"
        m = re.search(r"to (-?\d+) dBFS", lv)
        if m:
            tgt = f"{float(m.group(1)):.1f}"
        s.append(f"{n}. Normalize to the bird's loudest note: select a stretch with the bird but without "
                 f"handling thumps, read its peak (Analyze > Contrast or the meter), then Effect > Volume and "
                 f"Compression > Amplify the whole track so that peak sits at {tgt} dBFS ({lv}).")
        s.append(f"{n + 1}. Export as WAV with the original's encoding (File > Export Audio > WAV, same "
                 "encoding as the original). No notch, Clip Fix or Click Removal in this version.")
        s.append("")
    s += ["## Listening version (light restoration)", ""]
    n = 1
    R = L
    if _trim_text(R):
        s.append(f"{n}. Trim: delete {_trim_text(R)}.")
        n += 1
    c = R.get("clipping", {})
    if c.get("kind"):
        s.append(f"{n}. Clipping ({c['kind']}, peak {c['peak_db']:+.1f} dBFS): select the clipped "
                 "stretches (red marks in the review page), Effect > Noise Removal and Repair > "
                 "Clip Fix, Threshold of clipping 95 %, Reduce amplitude -6 dB. The Python declipper "
                 "is better for phone files that went over full scale; use Clip Fix only for hard "
                 "flat tops.")
        n += 1
    if R.get("clicks"):
        times = ", ".join(f"{a:.2f}" for a, _ in R["clicks"][:12])
        s.append(f"{n}. Clicks at {times}{' …' if len(R['clicks']) > 12 else ''} s: zoom in, select "
                 "a few ms around each, Effect > Noise Removal and Repair > Repair (max. 128 samples), "
                 "or Click Removal (Threshold 200, Max spike width 20) on the whole track.")
        n += 1
    if R.get("hp", {}).get("hz"):
        s.append(f"{n}. Effect > EQ and Filters > High-Pass Filter: Frequency {R['hp']['hz']:.0f} Hz, "
                 f"Rolloff {R['hp']['slope_db_oct']} dB per octave ({R['hp']['why']}).")
        n += 1
    if R.get("lp", {}).get("hz"):
        s.append(f"{n}. Effect > EQ and Filters > Low-Pass Filter: Frequency {R['lp']['hz']:.0f} Hz, "
                 f"Rolloff 48 dB per octave ({R['lp']['why']}).")
        n += 1
    if R.get("handling"):
        times = ", ".join(f"{a:.1f}–{b:.1f}" for a, b in R["handling"][:10])
        s.append(f"{n}. Handling bursts at {times}{' …' if len(R['handling']) > 10 else ''} s: "
                 f"select each in time AND below {R['handling_hp']:.0f} Hz (Spectral Selection in "
                 "the spectrogram), then Effect > EQ and Filters > Spectral Delete or Spectral edit "
                 "shelves. Never go above the bird's lowest note.")
        n += 1
    for q in R.get("tones", []):
        if "cut_db" not in q:
            s.append(f"{n}. Steady tone at {q['f0']} Hz lies inside the bird's band: left alone "
                     "(a cut there would take the bird's own notes with it).")
            n += 1
            continue
        lo, hi = q["f0"] - q["bw"] / 2, q["f0"] + q["bw"] / 2
        s.append(f"{n}. Steady insect/tone {q['f0']} Hz (about {lo:.0f}–{hi:.0f} Hz, {q['prom_db']} dB above the "
                 f"background): Effect > EQ and Filters > Filter Curve EQ, points 0 dB at {lo - q['bw'] / 2:.0f} Hz, "
                 f"-{q['cut_db']:.0f} dB at {lo:.0f} and {hi:.0f} Hz, 0 dB at {hi + q['bw'] / 2:.0f} Hz. "
                 f"(Notch Filter {q['f0']} Hz, Q {max(0.1, q['f0'] / q['bw']):.1f} is the quick full-depth version.)")
        n += 1
    if any("noise reduction" in d for d in R.get("done", [])):
        a, b = R["noise_profile"][0]
        s.append(f"{n}. Noise Reduction, two steps: select {a:.1f}–{b:.1f} s (no bird), Effect > Noise "
                 "Removal and Repair > Noise Reduction > Get Noise Profile. Then select all and open "
                 f"it again: Noise reduction {_nr_db(R, 6)}, Sensitivity 6.00, Frequency smoothing 6 bands, "
                 "Reduce. Listen for watery or warbling artifacts; a second pass is allowed "
                 "only if the first is clean.")
        n += 1
    s.append(f"{n}. Effect > Volume and Compression > Normalize: Peak amplitude {_peak_db(R, -3.0):.1f} dB "
             "(the scripts set the bird's level, not the loudest click, so this is approximate).")
    s.append("")
    s.append("Processing note for the upload: " + R.get("processing_note", ""))
    s.append("")
    s.append("Macro lines (Tools > Macro Manager > New, or `python3 audacity.py apply`):")
    s.append("")
    s += ["    " + q for q in macro_lines(R)]
    return "\n".join(s) + "\n"


# ------------------------------------------------------------------------------------------
# mod-script-pipe client
# ------------------------------------------------------------------------------------------
class Pipe:
    def __init__(self):
        if sys.platform == "win32":
            self.to_name, self.from_name, self.eol = r"\\.\pipe\ToSrvPipe", r"\\.\pipe\FromSrvPipe", "\r\n\0"
        else:
            uid = os.getuid()
            self.to_name = f"/tmp/audacity_script_pipe.to.{uid}"
            self.from_name = f"/tmp/audacity_script_pipe.from.{uid}"
            self.eol = "\n"
        if not (os.path.exists(self.to_name) and os.path.exists(self.from_name)):
            raise SystemExit("mod-script-pipe not found: start Audacity and enable it in "
                             "Settings > Modules (mod-script-pipe = Enabled), then restart Audacity.")
        self.to = open(self.to_name, "w")
        self.fr = open(self.from_name, "r")

    def do(self, cmd):
        self.to.write(cmd + self.eol)
        self.to.flush()
        lines = []
        while True:
            line = self.fr.readline()
            if line == "\n" and lines:
                break
            if line == "":
                time.sleep(0.01)
                continue
            lines.append(line)
        return "".join(lines).strip()


def cmd_open(files):
    p = Pipe()
    for f in files:
        print(p.do(f'Import2: Filename="{os.path.abspath(f)}"'))
    print(p.do('SelectTracks: Track=0 TrackCount=100 Mode="Set"'))
    print(p.do('SetTrack: Display="Spectrogram"'))
    print(p.do("ZoomNormal:"))


def cmd_apply(report, track=0):
    R = json.load(open(report))
    p = Pipe()
    print(p.do(f'SelectTracks: Track={track} TrackCount=1 Mode="Set"'))
    print(p.do("SelectAll:"))
    for line in macro_lines(R):
        print(line, "->", p.do(line.replace(":", ": ", 1)))
    print("Noise Reduction is not scriptable with a profile: do it by hand (see the recipe).")


def main(argv):
    if not argv or argv[0] not in ("recipe", "macro", "check", "open", "apply"):
        print(__doc__)
        return 2
    if argv[0] == "recipe":
        reps = [json.load(open(a)) for a in argv[1:3]]
        L = next((r for r in reps if r.get("profile") == "listen"), reps[0])
        A = next((r for r in reps if r.get("profile") == "archive"), None)
        print(recipe_markdown(L, A))
    elif argv[0] == "macro":
        R = json.load(open(argv[1]))
        with open(argv[2], "w") as fh:
            fh.write("\n".join(macro_lines(R)) + "\n")
        print("wrote", argv[2])
    elif argv[0] == "check":
        print(Pipe().do("Help: Command=Help"))
    elif argv[0] == "open":
        cmd_open(argv[1:])
    elif argv[0] == "apply":
        tr = int(argv[argv.index("--track") + 1]) if "--track" in argv else 0
        cmd_apply(argv[1], tr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
