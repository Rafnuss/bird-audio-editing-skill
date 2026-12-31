# bird-audio-editing

A [Claude Code](https://claude.com/claude-code) skill that edits bird sound recordings (often made
with a phone) conservatively, and lets you judge the result by ear before anything is delivered.

Ask Claude something like *"Clean up the recordings in ~/sounds/2026-11 for eBird and make me a
nicer version to listen to"*, and it analyses each file, writes two processed versions next to
(never over) the originals, and opens a review page where you compare them.

## Two versions, and why

| Version | For | What it does |
|---|---|---|
| **archive** | eBird / Macaulay Library, xeno-canto | trims handling noise at the ends; a low-cut only when wind or rumble masks the bird (up to 500 Hz, 1 kHz in strong wind, always below the bird); a light 3 dB noise reduction only where the background is audible; the bird's peak to −3 dBFS with handling thumps lowered. No high-cut, notch, declipping or click repair. |
| **listen** | listening, talks, a declared xeno-canto upload | declipping, click repair, adaptive low-cut (high-pass) 100–500 Hz that never reaches the bird's lowest note, high-cut (low-pass) above the bird, band-cuts on steady insect tones outside the bird band, local low-cut on handling bursts, light noise reduction (6 dB), level. |

Sound archives want an accurate copy of what was recorded; listeners want something pleasant.
One file cannot be both, so the skill makes two and says which goes where.

**Archive rules in short** (details, quotes and sources in
[references/archive-rules.md](references/archive-rules.md)):

- **eBird / Macaulay Library**: trim, normalise the loudest target sound to −3 dB peak, and
  filter low-frequency noise only where it masks the bird. Heavy filtering, removing other birds
  or insects, reconstructed sound and noise reduction ("AI or otherwise") are not acceptable and
  can get a recording tagged *Over-edited* or *Artificial*. The archive version's 3 dB noise
  reduction is a deliberate, declared departure; set `"*": {"archive.nr_db": 0}` in
  `overrides.json` (or `--set nr_db=0`) for strictly compliant files.
- **xeno-canto**: recordists are asked to avoid filtering; an upload's sound can never be
  replaced later, only its metadata. Upload the archive version, or the listen version with its
  processing note in Remarks.
- **Declare the processing** in either case: each processed file comes with a one-line
  processing note for the eBird media comments (per recording, in Manage Media) or the
  xeno-canto Remarks.

## What it detects

The chain's band edge (a phone voice path stops at ~7.4 kHz; nothing above it is ever
reinvented), clipping (including a converter overloaded before the ADC), clicks, handling bursts
(without mistaking owl hoots or dove coos for them), the band the birds use, steady insect
tones, wind, and the quietest stretches for the noise profile. Low-voiced groups (owls, doves,
bitterns, nightjars, …) are recognised from the file name and keep a lower low-cut.

## Review page

A local page shows the original and both versions as spectrograms, plays them at the same
loudness and switches between them at the same moment (keys 1/2/3), with marks for everything
that was detected. Each recording comes with a suggested species and eBird checklist (your public
checklists, matched by time) and a suggested trim around the bird, with edges to drag; accept it or
leave it out. `review.py finish` cuts the accepted recordings and lists them in `accepted.csv`. Feedback chips and notes go back to Claude, which turns them into per-file
settings (`overrides.json`) and rebuilds.

## Audacity

Every build also writes the same processing as Audacity 3.7 steps with the exact values (a
recipe per file), and `scripts/audacity.py` can write a macro or drive a running Audacity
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
standard library. `import_phone.py` also needs `adb`. Audacity 3.7 is optional.

## Using the scripts directly

```bash
PY="uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python"
python3 scripts/import_phone.py copy sounds/                # new Merlin recordings from an Android phone (adb)
python3 scripts/import_phone.py delete sounds/              # list what can be deleted there; --yes deletes
$PY scripts/cleanup.py analyze IN.wav                       # what it detects, as JSON
$PY scripts/cleanup.py clean IN.wav OUT.wav --profile listen --set nr_db=5 --report OUT.json
$PY scripts/review.py build review-1 sounds/*.wav --jobs 6  # both versions + review page
python3 scripts/ebird_checklists.py "Your Name" KE review-1/ebird sounds/*.wav   # then build with --checklists review-1/ebird
python3 scripts/review.py serve review-1 --port 8791        # open the printed URL
$PY scripts/review.py finish review-1                       # the accepted recordings, cut at the chosen trim
python3 scripts/audacity.py recipe review-1/reports/01_listen.json review-1/reports/01_archive.json
$PY scripts/recover_crops.py crops/ originals/ recovered/   # 16-bit crops -> float, peaks restored
python3 scripts/by_checklist.py checklists.csv review-1/processed/listen by-checklist/
```

## Layout

```
SKILL.md                      instructions Claude follows
scripts/import_phone.py       copy Merlin recordings from an Android phone, verify, free the space
scripts/cleanup.py            detection and repair (archive and listen profiles)
scripts/review.py             batch build of both versions + the A/B review page, feedback server
scripts/review_template.html  the review page
scripts/ebird_checklists.py   fetch your eBird checklists and suggest checklist and species
scripts/audacity.py           Audacity recipe, macro and mod-script-pipe control (standard library only)
scripts/recover_crops.py      recover crops exported at 16-bit from 32-bit float originals
scripts/by_checklist.py       sort processed files into one folder per eBird checklist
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
