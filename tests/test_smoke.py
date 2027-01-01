#!/usr/bin/env python3
"""Smoke tests on generated recordings (no real audio needed).

Run from the repository root:
  uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib --with pytest \
      pytest -q tests
or without pytest:
  uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib \
      python tests/test_smoke.py
"""
import hashlib
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
import soundfile as sf
from scipy import signal

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(ROOT, "scripts")
sys.path.insert(0, SCRIPTS)
import cleanup  # noqa: E402

SR = 44100


def song(dur=12.0, seed=0):
    """Clean 'bird': 0.3-s whistled notes sweeping 2.5-4.5 kHz, one every 1.2 s."""
    t = np.arange(int(dur * SR)) / SR
    y = np.zeros_like(t)
    for s0 in np.arange(1.5, dur - 1.5, 1.2):
        k = (t >= s0) & (t < s0 + 0.3)
        tt = t[k] - s0
        ph = 2 * np.pi * (2500 * tt + 0.5 * (2000 / 0.3) * tt ** 2)
        y[k] += np.sin(ph) * np.sin(np.pi * tt / 0.3) ** 2
    return y


def field_recording(path, seed=0):
    """Song + hiss + strong wind rumble + a handling thump at the start, 16-bit like a phone file."""
    rng = np.random.default_rng(seed)
    n = int(12.0 * SR)
    y = 0.3 * song()
    y += 0.005 * rng.standard_normal(n)
    wind = signal.sosfilt(signal.butter(2, 120, "lowpass", fs=SR, output="sos"), rng.standard_normal(n))
    y += 0.15 * wind / np.std(wind)
    i, m = int(0.3 * SR), 4000                  # thump: a broadband burst with low-frequency weight
    burst = signal.sosfilt(signal.butter(2, 400, "lowpass", fs=SR, output="sos"), rng.standard_normal(m))
    y[i:i + m] += 0.9 * burst / np.abs(burst).max() * np.exp(-np.arange(m) / 1500)
    sf.write(path, np.clip(y, -1, 1).astype(np.float32), SR, subtype="PCM_16")


def overloaded_float(path, seed=1):
    """A full-band float file overloaded *before* the converter: soft-limited tops above 0 dBFS,
    then the converter's anti-alias filter at ~18 kHz (an 'edge' at >= 0.4 x sr)."""
    rng = np.random.default_rng(seed)
    clean = 1.6 * song()
    knee, ceil = 0.9, 1.25
    a = np.abs(clean)
    lim = np.where(a > knee, np.sign(clean) * (knee + (ceil - knee) * np.tanh((a - knee) / (ceil - knee))), clean)
    lim += 0.003 * rng.standard_normal(len(lim))
    lp = signal.butter(10, 18000, "lowpass", fs=SR, output="sos")
    y = signal.sosfiltfilt(lp, lim)
    sf.write(path, y.astype(np.float32), SR, subtype="FLOAT")
    return signal.sosfiltfilt(lp, clean)


def md5(path):
    return hashlib.md5(open(path, "rb").read()).hexdigest()


def run_cli(*args):
    cmd = [sys.executable, os.path.join(SCRIPTS, "cleanup.py"), *args]
    out = subprocess.run(cmd, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def test_analyze_and_clean_cli():
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "test_wren.wav")
        field_recording(src)
        h0 = md5(src)
        R = run_cli("analyze", src)
        assert R["bird_band"] and 1500 < R["bird_band"][0] < 3000 and 4000 < R["bird_band"][1] < 7000, R["bird_band"]
        assert 100 <= R["hp"]["hz"] <= R["bird_band"][0] / 1.5    # low-cut stays below the bird
        out, rep = os.path.join(d, "out.wav"), os.path.join(d, "out.json")
        R = run_cli("clean", src, out, "--report", rep)
        y, sr = sf.read(out)
        assert sr == SR and sf.info(out).subtype == "PCM_16"
        assert np.isfinite(y).all() and np.abs(y).max() <= 1.0
        assert R["processing_note"].startswith("Processing:") and json.load(open(rep))["done"] == R["done"]
        assert md5(src) == h0, "the original was modified"
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "cleanup.py"), "clean", src, src],
                           capture_output=True, text=True)
        assert r.returncode != 0 and md5(src) == h0


def test_declip_converter_edge():
    """Declipping must use the bird band, not the converter's ~0.45 x sr edge."""
    with tempfile.TemporaryDirectory() as d:
        src = os.path.join(d, "overloaded.wav")
        truth = overloaded_float(src)
        x, sr = sf.read(src, dtype="float64")
        R = cleanup.analyze(x, sr, "overloaded")
        assert R["clipping"]["kind"] == "over full scale"
        assert R["band_edge"] and R["band_edge"] >= 0.4 * sr, R["band_edge"]
        thr = R["_"]["clip_thr"]
        u = np.abs(x) > thr
        # what the old rule did (limit = the converter's edge) against the new one (bird band)
        y_old, _ = cleanup.declip(x - x.mean(), sr, thr, R["band_edge"], 80)
        y, Rc = cleanup.clean(x, sr, R)
        note = next(s for s in Rc["done"] if s.startswith("declipped"))
        lim_khz = float(note.split("band-limited to ")[1].split(" kHz")[0])
        assert lim_khz < 0.4 * sr / 1000, note
        y_new, _ = cleanup.declip(x - x.mean(), sr, thr, lim_khz * 1000, 80)
        err = lambda z: float(np.sqrt(np.mean((z[u] - truth[u]) ** 2)))
        e_clip, e_old, e_new = err(x), err(y_old), err(y_new)
        assert e_new < 0.6 * e_clip, (e_clip, e_old, e_new)
        assert e_new < 0.8 * e_old, (e_clip, e_old, e_new)


def test_recover_crops():
    """A 16-bit crop with clipped peaks is found in its float original and recovered."""
    with tempfile.TemporaryDirectory() as d:
        for sub in ("orig", "crops"):
            os.makedirs(os.path.join(d, sub))
        rng = np.random.default_rng(2)
        n = int(20.0 * SR)
        env = np.interp(np.arange(n), np.linspace(0, n, 40), rng.uniform(0.6, 1.0, 40))  # notes differ
        x = 1.4 * env * song(20.0) + 0.002 * rng.standard_normal(n)        # peaks above 0 dBFS
        sf.write(os.path.join(d, "orig", "2026-01-02 0700 site.wav"), x.astype(np.float32), SR, subtype="FLOAT")
        a, b, g = int(3.1 * SR), int(11.7 * SR), 0.9
        sf.write(os.path.join(d, "crops", "2026-01-02 0700 site wren.wav"),
                 np.clip(g * x[a:b], -1, 1).astype(np.float32), SR, subtype="PCM_16")
        out = os.path.join(d, "out")
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "recover_crops.py"),
                            os.path.join(d, "crops"), os.path.join(d, "orig"), out], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        y, sr = sf.read(os.path.join(out, "2026-01-02 0700 site wren.wav"))
        assert len(y) == b - a and np.abs(y).max() > 1.1          # the peaks came back
        assert np.max(np.abs(y - g * x[a:b])) < 1e-3


def test_by_checklist():
    """Files go to the latest checklist that started before them; distances work in any hemisphere."""
    with tempfile.TemporaryDirectory() as d:
        src, out = os.path.join(d, "src"), os.path.join(d, "out")
        os.makedirs(src)
        for name in ("2026-03-01 0712 Mar 1 • (46,948, 7,447) wren.wav", "2026-03-01 0930 blackbird.wav",
                     "2026-03-02 0600 nothing.wav"):
            open(os.path.join(src, name), "wb").write(b"RIFF")
        ck = os.path.join(d, "checklists.csv")
        with open(ck, "w") as fh:
            fh.write("subId,isoObsDate,locName,latitude,longitude\n"
                     "S1,2026-03-01 07:00,A,46.95,7.45\nS2,2026-03-01 09:00,B,46.0,7.0\n")
        r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "by_checklist.py"), ck, src, out],
                           capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
        rows = {row["file"]: row for row in __import__("csv").DictReader(open(os.path.join(out, "index.csv")))}
        assert rows["2026-03-01 0712 Mar 1 • (46,948, 7,447) wren.wav"]["checklist"] == "S1"
        assert float(rows["2026-03-01 0712 Mar 1 • (46,948, 7,447) wren.wav"]["km_from_checklist"]) < 1
        assert rows["2026-03-01 0930 blackbird.wav"]["checklist"] == "S2"
        assert rows["2026-03-02 0600 nothing.wav"]["checklist"] == ""
        assert os.listdir(src)                                    # copied, not moved


def test_suggest_checklist():
    """The checklist running at the time wins, then the species on it that fits the file name."""
    import ebird_checklists as eb
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "checklists.csv"), "w") as fh:
            fh.write("subId,isoObsDate,durationHrs,locName,latitude,longitude\nS1,2026-03-01 06:00,3,A,0,0\n"
                     "S2,2026-03-01 07:00,0.5,B,0,0\nS3,2026-03-01 12:00,1,C,0,0\n")
        with open(os.path.join(d, "observations.csv"), "w") as fh:
            fh.write("subId,commonName\nS1,Tawny Owl\nS2,Eurasian Wren\nS2,Zitting Cisticola\n"
                     "S3,Common Swift\nS3,Little Swift\n")
        L = eb.load(d)

    def pick(name, hint):
        s = eb.suggest(name, hint, L)
        return s["checklist"], s["species"]
    assert pick("2026-03-01 0710 x", "cisticoéa") == ("S2", "Zitting Cisticola")      # typo
    assert pick("2026-03-01 0710 x", "tawny owl") == ("S1", "Tawny Owl")              # the longer list has it
    assert pick("2026-03-01 07_10", "2026-03-01 07_10") == ("S2", "")                 # unnamed
    assert pick("2026-03-01 1230 x", "swift") == ("S3", "")                           # two swifts: not guessed
    assert pick("2026-03-01 1600 x", "wren") == ("S3", "")                            # after the last list
    night = dict(L[0], subId="S4", start=L[0]["start"].replace(hour=23), end=L[0]["start"].replace(day=2, hour=1))
    assert eb.suggest("2026-03-02 0010 x", "tawny owl", L + [night])["checklist"] == "S4"     # after midnight
    assert pick("2026-03-01 0500 x", "wren") == ("", "") == pick("2026-03-02 0800 x", "wren")


def test_suggest_trim():
    """The trim keeps the bird's passage and leaves out a loud noise and an empty stretch."""
    rng = np.random.default_rng(1)
    x = 0.003 * rng.standard_normal(30 * SR)
    x[8 * SR:20 * SR] += 0.2 * song(12.0)                  # notes from 9.5 to 18.6 s
    x[24 * SR:27 * SR] += 0.2 * rng.standard_normal(3 * SR)
    a, b = cleanup.suggest_trim(cleanup.analyze(x, SR))
    assert 7.5 < a < 9.5 and 18.3 < b < 20.7, (a, b)
    assert cleanup.suggest_trim(cleanup.analyze(x, SR, overrides=dict(trim_s=[2, 5]))) == [2, 5]


def test_quiet_noise():
    """A marked thump drops to the background; the sound around it is untouched."""
    x = 0.01 * np.random.default_rng(3).standard_normal(6 * SR)
    y = x.copy()
    y[3 * SR:int(3.3 * SR)] += 0.3 * np.random.default_rng(4).standard_normal(int(0.3 * SR))
    z = cleanup.quiet_noise(y.copy(), SR, 2.99, 3.31)
    assert np.array_equal(z[:int(2.9 * SR)], x[:int(2.9 * SR)]) and np.array_equal(z[int(3.4 * SR):], x[int(3.4 * SR):])
    assert z[3 * SR:int(3.3 * SR)].std() < 0.012 and len(z) == len(x)


def test_noise_reduction_by_hand():
    """A hissy recording gets 9 dB, unless the amount is set by hand."""
    x = 0.02 * song(8.0) + 0.006 * np.random.default_rng(6).standard_normal(8 * SR)
    done = [" ".join(cleanup.clean(x, SR, cleanup.analyze(x, SR, overrides=o))[1]["done"])
            for o in (dict(nr_strong_below=99), dict(nr_strong_below=99, nr_db=3))]
    assert "noise reduction 9 dB" in done[0] and "noise reduction 3 dB" in done[1], done


def test_cut_out():
    """A stretch is replaced by a short silence; the page's version keeps the time axis."""
    x = 0.2 * song(12.0) + 0.002 * np.random.default_rng(5).standard_normal(12 * SR)
    R = cleanup.analyze(x, SR, overrides=dict(cut_s=[[4, 9]], cut_gap_s=1.5))
    R["trim"] = [1.0, 11.0]
    y, Rc = cleanup.clean(x, SR, R)
    assert abs(len(y) / SR - 6.5) < 0.01 and np.abs(y[int(3.05 * SR):int(4.45 * SR)]).max() == 0
    assert np.abs(y[int(1 * SR):int(2.5 * SR)]).max() > 0.1 and "cut out" in Rc["processing_note"]
    assert len(cleanup.clean(x, SR, R, join=False)[0]) == 10 * SR
    short = cleanup.analyze(x, SR, overrides=dict(cut_s=[[4, 5]]))       # shorter than the gap: silenced
    short["trim"] = [1.0, 11.0]
    y, Rc = cleanup.clean(x, SR, short)
    assert len(y) == 10 * SR and np.abs(y[int(3.05 * SR):int(3.95 * SR)]).max() == 0
    assert "1 s cut out, replaced by 1 s" in " ".join(Rc["done"])
    R["trim"] = [5.0, 11.0]                                  # the cut reaches past the trim
    assert abs(len(cleanup.clean(x, SR, R)[0]) / SR - 3.5) < 0.01


def test_review_one_by_one():
    """Each recording goes on its own: one is accepted and leaves, one comes back changed, one waits."""
    import urllib.error
    import urllib.request
    with tempfile.TemporaryDirectory() as d:
        src, out = [os.path.join(d, f"2026-03-01 071{i} wren.wav") for i in range(3)], os.path.join(d, "review")
        for i, f in enumerate(src):
            sf.write(f, 0.2 * song(12.0) + 0.002 * np.random.default_rng(i).standard_normal(12 * SR), SR, subtype="FLOAT")

        def review(*a):
            return subprocess.run([sys.executable, os.path.join(SCRIPTS, "review.py"), *a], check=True,
                                  capture_output=True, text=True).stdout
        assert "2 added, 2 open" in review("add", out, *src, "--open", "2", "--jobs", "2")
        assert abs(sf.info(os.path.join(out, "audio", "001_proc.wav")).duration - 12) < 0.01    # untrimmed preview
        p = subprocess.Popen([sys.executable, os.path.join(SCRIPTS, "review.py"), "serve", out, "--port", "8890"],
                             stdout=subprocess.PIPE, text=True)
        try:
            url = p.stdout.readline().split()[1].replace("index.html", "")

            def state():
                return json.load(urllib.request.urlopen(url + "state"))

            def decide(rid, decision, iteration=1, **kw):
                rec = dict(id=rid, iteration=iteration, species="Eurasian Wren", checklist="S1", note="", tags=[],
                           trim=[3.0, 7.5], decision=decision, media_note="", sounds=["Song", "Call"], rating=4,
                           recorder="Phone")
                try:
                    return urllib.request.urlopen(url + "decide", json.dumps({**rec, **kw}).encode()).status
                except urllib.error.HTTPError as e:
                    return e.code
            decide("002", "skip")
            assert decide("002", "") == 200 and not state()["decisions"]            # undone
            decide("001", "accept", media_note="Two birds. " + state()["recs"][0]["proc"]["processing_note"])
            assert '"001"' in review("wait", out, "--quiet", "0")
            decide("002", "change", note="more low-cut")
            taken = [json.loads(s) for s in review("wait", out, "--quiet", "0", "--again").splitlines()]
            assert [(t["id"], t["decision"]) for t in taken] == [("001", "accept"), ("002", "change")]
            assert decide("001", "") == 409                                          # too late to undo
            with open(os.path.join(out, "overrides.json"), "w") as fh:
                json.dump({"0710 wren.wav": {"focal": "European Robin", "nr_db": 3}}, fh)
            review("finish", out, "001")
            with open(os.path.join(out, "overrides.json"), "w") as fh:
                json.dump({"0711 wren.wav": {"hp": 900}}, fh)
            review("redo", out, "002")
            s = state()
            r, = s["recs"]
            assert s["done"] == 1 and not s["decisions"]
            assert (r["id"], r["iteration"], r["asked"], r["proc"]["hp"]["hz"]) == ("002", 2, "more low-cut", 900)
            assert r["suggested"] == "Eurasian Wren"                                 # and the species
            assert r["proc"]["trim"] == [3.0, 7.5]                                   # the user's trim is kept
            assert decide("002", "accept") == 409                                    # page shows an old iteration
            assert "1 added, 2 open" in review("add", out, *src, "--open", "2")
        finally:
            p.terminate()
            p.wait()
            p.stdout.close()
        assert os.listdir(os.path.join(out, "accepted")) == [os.path.basename(src[0])]
        assert abs(sf.info(os.path.join(out, "accepted", os.path.basename(src[0]))).duration - 4.5) < 0.01
        row, = __import__("csv").DictReader(open(os.path.join(out, "accepted.csv")))
        assert row["species"] == "European Robin" and "noise reduction 3 dB" in row["media_note"]
        assert row["checklist"] == "S1" and row["start_s"] == "3.0" and row["end_s"] == "7.5"
        assert row["media_note"].startswith("Two birds. Processing: ") and "trimmed" not in row["media_note"]
        assert (row["sounds"], row["rating"], row["recorder"], row["playback"]) == ("Song; Call", "4", "Phone", "")


def test_birdnet_names():
    from birdnet_check import key
    assert key("Gray Wren-Warbler") == key("Grey Wren-Warbler")
    assert key("White-browed Scrub-Robin") == key("White-browed Scrub Robin")
    assert key("Gray Sunbird") != key("Gray Wren-Warbler")


def test_import_phone():
    """New recordings are copied and verified; only those with an identical copy are deleted."""
    with tempfile.TemporaryDirectory() as d:
        phone, dest, bin_ = (os.path.join(d, n) for n in ("phone", "dest", "bin"))
        for p in (phone, dest, bin_):
            os.makedirs(p)
        # a stand-in for adb: runs the shell commands on a local folder; "bad" files arrive damaged
        with open(os.path.join(bin_, "adb"), "w") as fh:
            fh.write(f"""#!/bin/sh
if [ "$1" = shell ]; then exec sh -c "$(printf %s "$2" | sed 's|/sdcard/Music/Merlin|{phone}|g')"; fi
cp -p "$(printf %s "$3" | sed 's|/sdcard/Music/Merlin|{phone}|')" "$4"
case "$3" in *bad*) echo x >> "$4";; esac
""")
        os.chmod(os.path.join(bin_, "adb"), 0o755)
        wren, owl = "2026-03-01 0712 Mar 1 • (46,948, 7,447) wren's $(x).wav", "2026-03-01 0930 owl.wav"
        for name in (wren, owl, "bad.wav", "taken.wav", ".pending-1.wav"):
            with open(os.path.join(phone, name), "w") as fh:
                fh.write(name)
        with open(os.path.join(dest, "taken.wav"), "w") as fh:
            fh.write("another recording")

        def run(*args):
            r = subprocess.run([sys.executable, os.path.join(SCRIPTS, "import_phone.py"), *args],
                               capture_output=True, text=True,
                               env={**os.environ, "PATH": bin_ + os.pathsep + os.environ["PATH"]})
            assert not r.stderr, r.stderr
            return r.returncode, r.stdout

        code, out = run("copy", dest)
        assert code == 1 and "2 copied, 0 already" in out and "2 not copied" in out
        assert sorted(os.listdir(dest)) == sorted([wren, owl, "taken.wav"])
        os.rename(os.path.join(dest, owl), os.path.join(dest, "tawny owl.wav"))
        assert "0 copied, 2 already" in run("copy", dest)[1]     # renamed here, not copied again
        assert "2 recordings" in run("delete", dest)[1]
        assert len(os.listdir(phone)) == 5                       # listing deletes nothing
        run("delete", dest, "--yes")
        assert sorted(os.listdir(phone)) == [".pending-1.wav", "bad.wav", "taken.wav"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn()
            print("ok", name)
