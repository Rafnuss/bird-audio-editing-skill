#!/usr/bin/env python3
"""Which birds BirdNET hears in a stretch of a recording. Runs on this computer: the sound is not
sent anywhere. The model (BirdNET 3.0, 350 MB) is downloaded at the first use.

Usage:
  uv run --python 3.12 --with birdnet python birdnet_check.py FILE START END [--species NAME]
         [--place LAT LON YYYY-MM-DD]

START and END in seconds. With --place, only species that BirdNET's location model expects there at
that time of year. Prints one JSON object: species (name, confidence of the best 3 s, number of
3 s windows, best first) and known (whether BirdNET has the species NAME at all).
"""
import argparse
import json
import os
import re
import tempfile
from datetime import date


def key(name):
    """Same key for eBird's and BirdNET's spelling: Gray Wren-Warbler, Grey Wren-Warbler."""
    return re.sub(r"[^a-z]", "", name.lower().replace("grey", "gray"))


def main():
    import birdnet
    import soundfile as sf
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("start", type=float)
    ap.add_argument("end", type=float)
    ap.add_argument("--species", default="")
    ap.add_argument("--place", nargs=3)
    a = ap.parse_args()
    model = birdnet.load("acoustic", "3.0", "onnx")
    labels = list(model.species_list)
    only = None
    if a.place:
        lat, lon, day = float(a.place[0]), float(a.place[1]), date.fromisoformat(a.place[2])
        week = (day.month - 1) * 4 + min(4, (day.day - 1) // 7 + 1)      # BirdNET counts 48 weeks
        near = birdnet.load("geo", "4.0", "onnx").predict(lat, lon, week=week, min_confidence=0.03).to_set()
        # the two models can differ in one of the names of a species
        sci, com = {s.split("_")[0] for s in near}, {key(s.split("_")[1]) for s in near}
        only = [s for s in labels if s.split("_")[0] in sci or key(s.split("_")[1]) in com]
    with tempfile.TemporaryDirectory() as tmp:
        sr = sf.info(a.file).samplerate
        x, _ = sf.read(a.file, start=int(a.start * sr), stop=int(a.end * sr))
        clip = os.path.join(tmp, "clip.wav")
        sf.write(clip, x, sr)
        d = model.predict(clip, top_k=5, overlap_duration_s=1.5, default_confidence_threshold=0.1,
                          custom_species_list=only, n_workers=1).to_dataframe()
    best = d.groupby("species_name").confidence.agg(["max", "count"]).sort_values("max", ascending=False)
    print(json.dumps(dict(
        species=[dict(name=s.split("_")[1], confidence=round(float(r["max"]), 2), windows=int(r["count"]))
                 for s, r in best.head(5).iterrows()],
        known=key(a.species) in {key(s.split("_")[1]) for s in labels})))


if __name__ == "__main__":
    main()
