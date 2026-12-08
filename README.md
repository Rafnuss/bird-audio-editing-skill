# bird-audio-editing

A [Claude Code](https://claude.com/claude-code) skill that edits bird sound recordings (made with
a phone, typically) conservatively and lets you judge the result by ear before anything is delivered.

For every recording it writes two versions and never touches the original:

| Version | For | What it does |
|---|---|---|
| **archive** | eBird / Macaulay Library, xeno-canto | trims handling noise at the ends, a low-cut only when wind or rumble masks the bird (up to 500 Hz, 1 kHz in strong wind, always below the bird), a light 3 dB noise reduction only where the background is audible, the bird's peak to −3 dBFS with handling thumps lowered. No notch, declipping or click repair. Macaulay's rules allow no noise reduction at all: the 3 dB pass is declared and can be switched off. |
| **listen** | listening, talks, a declared xeno-canto upload | declipping, click repair, adaptive low-cut (high-pass) 100–500 Hz that never reaches the bird's lowest note, high-cut (low-pass) above the bird, band-cuts on steady insect tones outside the bird band, local low-cut on handling bursts, light noise reduction (6 dB), level. |

It detects what each file needs: the chain's band edge (a phone voice path stops at ~7.4 kHz),
clipping, clicks, handling bursts (without mistaking owl hoots or dove coos for them), the band
the birds use, steady insect tones and the quietest stretches for the noise profile. Low-voiced
groups (owls, doves, bitterns, nightjars, …) are recognised from the file name and keep a lower
low-cut.

A local review page shows the original and both versions as spectrograms, plays them at the
same loudness and switches between them at the same moment, with marks for everything that was
detected. Feedback chips and notes go back to Claude, which turns them into per-file settings
and rebuilds. Each processed file comes with a processing note to paste into the eBird media
notes or xeno-canto Remarks, and with the same steps written out for Audacity (recipe, macro,
or live control through mod-script-pipe).

## Install

```bash
git clone https://github.com/rafnuss/bird-audio-editing-skill.git ~/Documents/GitHub/bird-audio-editing-skill
ln -sfn ~/Documents/GitHub/bird-audio-editing-skill ~/.claude/skills/bird-audio-editing
```

Requirements: [uv](https://docs.astral.sh/uv/) (the scripts run with
`uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib`, nothing
to install by hand) and Python 3.10+. Audacity 3.7 is optional.

Then ask Claude, for example: *"Clean up the recordings in ~/sounds/2026-11 for eBird and make
me a nicer version to listen to"*.

## Using the scripts directly

```bash
PY="uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python"
$PY scripts/cleanup.py analyze IN.wav                       # what it detects, as JSON
$PY scripts/cleanup.py clean IN.wav OUT.wav --profile listen --set nr_db=5 --report OUT.json
$PY scripts/review.py build review-1 sounds/*.wav --jobs 6  # both versions + review page
python3 scripts/review.py serve review-1 --port 8791        # open http://127.0.0.1:8791/index.html
python3 scripts/audacity.py recipe review-1/reports/01_listen.json review-1/reports/01_archive.json
```

## Layout

```
SKILL.md                      instructions Claude follows
scripts/cleanup.py            detection and repair (archive and listen profiles)
scripts/review.py             batch build of both versions + the A/B review page, feedback server
scripts/review_template.html  the review page
scripts/audacity.py           Audacity recipe, macro and mod-script-pipe control (standard library only)
references/archive-rules.md   Macaulay Library / eBird and xeno-canto rules, with sources
references/practice.md        recordist and restoration practice, with sources
references/audacity.md        Audacity 3.7 effects, macros and scripting
references/processing.md      what the scripts detect and decide, every setting, known limits
```

## Limits

Defaults were tuned on phone recordings (built-in microphone). The scripts repair; they do not
reconstruct. Bandwidth a phone or codec cut off stays missing,
heavy overload can only be softened, and broad insect choruses or other birds are never removed.
Check every result by ear. Rules of the archives change: references/archive-rules.md records
what was checked and when.

## License

MIT
