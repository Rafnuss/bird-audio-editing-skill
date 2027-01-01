# bird-audio-editing

A [Claude Code](https://claude.com/claude-code) skill that edits bird sound recordings (often made
with a phone) conservatively, and lets you judge the result by ear before anything is delivered.

Ask Claude something like *"Clean up the recordings in ~/sounds/2026-11 for eBird and make me a
nicer version to listen to"*, and it analyses each file, writes a processed version next to
(never over) the originals, and opens a review page where you compare them.

## What it does

One processed version per recording, with a light touch: declipping, click repair, adaptive low-cut
(high-pass) 100–500 Hz that never reaches the bird's lowest note (1 kHz in strong wind), high-cut
(low-pass) above the bird, band-cuts on steady insect tones outside the bird band, local low-cut on
handling bursts, light noise reduction (6 dB), a trim around the bird, and level.

**Sound archives ask for less.** eBird / Macaulay Library accepts trimming, normalising and a
low-cut against wind, but not noise reduction or removing insects, and can tag a recording
*Over-edited*; xeno-canto asks recordists to avoid filtering. For stricter files, switch those steps
off (`"*": {"nr_db": 0, "notch": 0, "lp": 0, "declip": 0, "declick": 0, "handling_fix": 0}` in
`overrides.json`). Each processed file comes with a one-line processing note for the eBird media
comments or the xeno-canto Remarks. Rules and sources:
[references/archive-rules.md](references/archive-rules.md).

## What it detects

The chain's band edge (a phone voice path stops at ~7.4 kHz; nothing above it is ever
reinvented), clipping (including a converter overloaded before the ADC), clicks, handling bursts
(without mistaking owl hoots or dove coos for them), the band the birds use, steady insect
tones, wind, and the quietest stretches for the noise profile. Low-voiced groups (owls, doves,
bitterns, nightjars, …) are recognised from the file name and keep a lower low-cut.

## Review page

A local page shows the original and processed versions as spectrograms, plays them at the same
loudness and switches between them at the same moment (keys 1/2), with marks for everything
that was detected. Each recording comes with a suggested species and eBird checklist (your public
checklists, matched by time) and a suggested trim around the bird, with edges to drag; accept it or
leave it out. Each recording goes on its own: Claude applies its comment first, then finishes an accepted one (`accepted/`, `accepted.csv`) or puts a changed one back on the page as the next iteration, while you go on with the others.

## Audacity

Every build also writes the same processing as Audacity 3.7 steps with the exact values (a
recipe per file, without stretches marked by hand), and `scripts/audacity.py` can write a macro or drive a running Audacity
through mod-script-pipe (enable it once in Settings > Modules, then restart Audacity). Noise
Reduction and spectral edits stay manual there. See [references/audacity.md](references/audacity.md).

## Install

```bash
git clone https://github.com/rafnuss/bird-audio-editing-skill.git ~/.claude/skills/bird-audio-editing
```

or clone anywhere and symlink the folder to `~/.claude/skills/bird-audio-editing`.

Requirements: Python 3.10+ and [uv](https://docs.astral.sh/uv/). The scripts run with
`uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python …`,
so there is nothing to install by hand. `review.py serve` and `audacity.py` need only the
standard library. The *Check with BirdNET* button runs BirdNET through uv (Python 3.12, a 350 MB model
downloaded at the first use). `import_phone.py` also needs `adb`. Audacity 3.7 is optional.

## Using the scripts directly

```bash
PY="uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python"
python3 scripts/import_phone.py copy sounds/                # new Merlin recordings from an Android phone (adb)
python3 scripts/import_phone.py delete sounds/              # list what can be deleted there; --yes deletes
$PY scripts/cleanup.py analyze IN.wav                       # what it detects, as JSON
$PY scripts/cleanup.py clean IN.wav OUT.wav --set nr_db=5 --report OUT.json
$PY scripts/review.py add review-1 sounds/*.wav --open 10   # process 10 recordings for the review page
python3 scripts/ebird_checklists.py review-1/ebird S123456789 S123456790   # your checklists of those days; then add with --checklists review-1/ebird
python3 scripts/review.py serve review-1 --port 8791        # open the printed URL
python3 scripts/review.py wait review-1                     # print the next decisions
$PY scripts/review.py redo review-1 002                     # again with overrides.json, as the next iteration
$PY scripts/review.py finish review-1 001                   # an accepted recording, cut at the chosen trim
python3 scripts/audacity.py recipe review-1/reports/001.json
$PY scripts/recover_crops.py crops/ originals/ recovered/   # 16-bit crops -> float, peaks restored
python3 scripts/by_checklist.py checklists.csv review-1/accepted by-checklist/
```

## Layout

```
SKILL.md                      instructions Claude follows
scripts/import_phone.py       copy Merlin recordings from an Android phone, verify, free the space
scripts/cleanup.py            detection and repair
scripts/review.py             processing + the A/B review page, one recording at a time
scripts/review_template.html  the review page
scripts/ebird_checklists.py   read eBird checklists by number and suggest checklist and species
scripts/birdnet_check.py      what BirdNET hears in a recording, on this computer
scripts/audacity.py           Audacity recipe, macro and mod-script-pipe control (standard library only)
scripts/recover_crops.py      recover crops exported at 16-bit from 32-bit float originals
scripts/by_checklist.py       sort recordings into one folder per eBird checklist
references/archive-rules.md   Macaulay Library / eBird and xeno-canto rules, with sources
references/practice.md        recordist and restoration practice, with sources
references/audacity.md        Audacity 3.7 effects, macros and scripting
references/processing.md      what the scripts detect and decide, every setting, known limits
tests/test_smoke.py           smoke tests on generated recordings
```

## Tests

```bash
uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib --with pytest pytest -q tests
```

## Limits

Defaults were tuned on phone recordings (built-in microphone). The scripts repair; they do not
reconstruct. Bandwidth a phone or codec cut off stays missing, heavy overload can only be
softened, and broad insect choruses or other birds are never removed. Check every result by
ear. Archive rules change: [references/archive-rules.md](references/archive-rules.md) records
what was checked and when.

## License

MIT, see [LICENSE](LICENSE).
