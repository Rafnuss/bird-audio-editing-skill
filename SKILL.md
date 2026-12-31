---
name: bird-audio-editing
description: Edit bird sound recordings (WAV, typically made with a phone) conservatively and review the result by ear. Use when asked to import Merlin recordings from an Android phone; to clean, denoise, filter, edit, "improve" or "make nicer" bird sound or audio recordings; to remove hiss, rumble, wind, handling noise, clicks, clipping or insect/cricket tones; to set a low-cut (high-pass, the "100–500 Hz filter") or high-cut (low-pass); to prepare recordings for eBird / Macaulay Library or xeno-canto upload or check what processing they allow; to compare original and processed versions with spectrograms; to diagnose a recording from its spectrograms (phone AGC, wind, handling, call-mode band limit, clipping); or to get Audacity steps, macros or live Audacity control for bird audio.
---

# Bird audio editing

Two outputs per recording, both written next to (never over) the original:

| Version | For | What it does |
|---|---|---|
| **archive** | eBird / Macaulay Library, xeno-canto | trim handling noise at the ends; low-cut (24 dB/oct) only if low noise is ≥ 10 dB above the bird, up to 500 Hz (1 kHz in strong wind), always below the bird; light 3 dB noise reduction only where the background is within 25 dB of the bird; the bird's peak to −3 dBFS (handling thumps excluded and lowered). |
| **listen** | listening, talks, a declared xeno-canto upload | declip, click repair, adaptive low-cut 100–500 Hz, high-cut above the bird, band-cuts on steady insect tones outside the bird band, local low-cut on handling bursts, light noise reduction (6 dB; 9 dB when the bird is less than 15 dB over the hiss and the result stays clean), level. |

Why two: Macaulay Library rejects heavy filtering, removing insects or other birds and
reconstructed sound, and tags offenders "Over-edited" or "Artificial" (hidden). Its rules also
say no noise reduction at all ("AI or otherwise"). The archive version's light 3 dB pass, only
where the background is audible and always declared, is a deliberate departure from that rule:
say so when the archive version is handed over, and set `"*": {"archive.nr_db": 0}` for strictly
compliant files if the user prefers. xeno-canto asks recordists to avoid filtering, and the sound of an upload can never be
replaced later, only its metadata. Details and sources: references/archive-rules.md.

**Calibrated on phone recordings** (phone built-in microphone, Merlin-style 16-bit 44.1 kHz WAV:
AGC levels near 0 dBFS, wind, handling, sometimes a call-mode band limit). Recordings from an
external microphone through an adapter or recorder can need other settings (see "Reading a phone
recording" below); review them before trusting the defaults. When one batch mixes recording
chains (two phones, phone mic and external mic), keep them apart by an **explicit list of files
per source** from the user, never by a file-name pattern: apps like Merlin name every source the
same way. Build each source as its own review, or label it with `"source"` in `overrides.json`.

## Rules that never bend
1. **Originals are read only.** Write to a new output folder, not inside the source folder and not
   into a folder another process writes to. `cleanup.py` refuses to overwrite its input.
2. **Never invent bandwidth.** A phone voice path ends at ~7.4 kHz; nothing above it comes back.
   No bandwidth extension, no AI "enhancement", no splicing.
3. **Never cut into the bird.** The low-cut stays ≥ 1.5× below the lowest sound event, the
   high-cut above the highest; steady tones inside the bird band are reported, not cut. Owls,
   doves, bitterns, nightjars and other low voices cap the low-cut at 100–200 Hz (species words
   in the file name or `--species`).
4. **Noise reduction is light**: listen 6 dB on the Audacity scale (5–7 dB; 9 dB on hissy files if no
   graininess appears), archive 3 dB and
   only where the background is audible. A second pass only if the first is clean. Listen for watery, warbling or "underwater" artifacts and for a bird that
   loses its soft notes or reverb tail. Less is better than more.
5. **Declare the processing** with the upload: on eBird, per recording in Manage Media (the media
   comments field of each asset); on xeno-canto, in Remarks. The text is in `notes.csv` and each
   report's `processing_note`, and must match the version actually uploaded.
6. **The user judges by ear** on the review page before anything is delivered.
7. **Level: the bird's peak to −3 dBFS** is the starting point (right for ~95 % of files).
   Handling thumps and clicks do not count; if they would then pass −1 dBFS they are lowered
   locally. A very loud background lowers the target by up to 6 dB. Anything else is a per-file
   `target_db` override after review.

## Terminology (use these words with the user)
**low-cut = high-pass**: removes everything below the cut-off (rumble, wind, handling, traffic).
People often call the 100–500 Hz rumble filter a "low-pass"; it is a low-cut. **high-cut =
low-pass**: removes everything above (hiss, insects above the bird). **band-cut / notch =
band-stop**: one narrow band (a steady cricket or engine tone). Write "low-cut (high-pass)" and
"high-cut (low-pass)" so nobody has to guess.

## Import from the phone
Merlin on Android saves its recordings in `Music/Merlin`. Name them with the species in Merlin
first: the species is read from the file name.

1. `python3 $S/scripts/import_phone.py copy DEST` copies the recordings DEST does not hold yet and
   checks each copy against the phone (SHA-256).
2. `python3 $S/scripts/import_phone.py delete DEST` lists the recordings with an identical copy in
   DEST, and their size. **Show the user the number, size and list, say that deleting is permanent
   and that the copy in DEST will be the only one, and ask.** Ask at every import: an earlier yes
   does not count.
3. Only after a yes: the same command with `--yes`.

It needs `adb` (`brew install --cask android-platform-tools`) and USB debugging: on the phone,
Settings > About phone > tap *Build number* seven times, then System > Developer options > *USB
debugging*, and accept the computer when the phone asks. DEST is the source folder of the workflow
below: never process into it.

## Workflow
`S` = this skill's folder (`~/.claude/skills/bird-audio-editing`). Python runs through uv:
`PY="uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python"`.

1. **Inputs and output folder.** List the files (WAV/FLAC; mono or stereo; any rate or bit
   depth, kept on output). Choose an output folder outside the source. Ask which recordings if
   there are many; 5–15 per review round works well. If the files are crops the user exported
   at 16/24-bit from 32-bit float originals, ask for the originals and recover the crops first:
   the export hard-clipped peaks the originals still hold (see "Crops from float originals").
2. **Look first** (optional, for one or two files): `$PY $S/scripts/cleanup.py analyze FILE.wav`.
   Tell the user what it found in plain words: band edge (chain limit), clipping, bird band,
   handling bursts, clicks, steady tones, proposed low-cut and high-cut.
   For recordings that go to eBird, fetch the user's public checklists of those days first:
   `python3 $S/scripts/ebird_checklists.py "NAME ON EBIRD" REGION OUT/ebird FILE...` (region code
   such as KE or CH-BE; key in `EBIRD_API_KEY`).
3. **Build the review**: `$PY $S/scripts/review.py build OUT FILE... --jobs 6 [--title "…"]
   [--checklists OUT/ebird]`
   (5–20 s per file). Writes `processed/{archive,listen}/`, `reports/`, `audacity/`,
   `notes.csv` and `index.html` (layout in the script's docstring).
4. **Show it.** Serve with `python3 $S/scripts/review.py serve OUT --port 8791` (standard library
   only; it exits after the user clicks *Send feedback*). In the Claude desktop app add a
   `.claude/launch.json` entry that runs this command and open it with `preview_start`; elsewhere
   run it in the background and give the URL. The page plays original / archive / listen at the
   same loudness (keys 1/2/3 switch at the same moment, X toggles), with overlays for trim,
   clipping (red), clicks (white), handling (yellow), noise profile (green), bird band and filter
   lines.
   Each card suggests a species (from the file name) and, with `--checklists`, the checklist running
   at that time; the user corrects them, drags the blue edges to adjust the suggested trim (around
   the best passage of the most prominent bird), picks the version, and clicks **Accept** or **Don't use**.
5. **Read `OUT/feedback.json`** (per recording: `id`, `file`, `decision` = accept, skip or empty,
   `species`, `checklist`, `version`, `trim` = [start, end] in s, `trim_moved`, `tags` = the chips ticked, `note`)
   and turn it into `overrides.json` (table below). Explain each change in one line. If the user
   pastes copied feedback in the chat instead, use that.
6. **Rebuild** with `--overrides overrides.json --iteration 2` into the same OUT, serve again.
   Carry a trim the user moved into `overrides.json` as `trim_s`, or the rebuild suggests its own.
   Decisions are kept for recordings whose processing did not change; the others are asked again.
   Repeat until every recording is decided. Keep `overrides.json` with the outputs: it is the record of
   the manual decisions.
7. **Deliver**: `$PY $S/scripts/review.py finish OUT` writes the accepted recordings, cut at the
   chosen trim, to `OUT/accepted/` and lists them in `OUT/accepted.csv` (file, version, species, checklist, processing
   note, comment), or `processed/archive/` and `processed/listen/` when there were no decisions. Say which
   version goes where (table at the top).

### Feedback → overrides
`overrides.json` keys match a substring of the file name (`"*"` = all files); `listen.` or
`archive.` limits a setting to one version.

| Feedback chip | Override (listen unless stated) |
|---|---|
| too much noise reduction / watery / artifacts | `"listen.nr_db": 4` (or 0 to switch it off) |
| more noise reduction | `"listen.nr_db": 7`, or `"listen.nr_passes": 2` (second pass kept only if clean); archive: `"archive.nr_need_db": 99` to apply its 3 dB everywhere |
| low-cut too high | `"hp": <lower Hz>` for both versions; check the bird's lowest note on the spectrogram |
| rumble / wind still there | `"hp": <higher Hz>` (above 500 Hz is fine for high-voiced birds), never above the bird's lowest note / 1.5 |
| high-cut too low | `"listen.lp": <higher Hz>` or 0 |
| hiss or insects above the bird | `"listen.nr_db": 9` or a band-cut; `"listen.lp"` not below 8000 (lower dulls the song) |
| tone cut hurts the bird | `"listen.notch": 0` |
| handling still audible | `"listen.handling_db": 14`; or a shorter `"trim_s": [start, end]` in seconds |
| a single thump or tick to remove | `"listen.quiet_s": [[start, end]]` in seconds, ending before the next note: lowered to the background, nothing cut |
| species typed in a comment (unknown sound: `bird sp.`) | `"focal": "bird sp."` |
| clicks left / bird notes damaged as clicks | `"listen.click_k": 9` / `"listen.declick": 0` |
| distorted peaks but no clipping detected | `"listen.declip_force": 1` (declips above 0.88 × peak; for soft-limited files rescaled below 0 dBFS) |
| too quiet / too loud | `"target_db": -1` / `-6` (both versions; prefix `archive.` or `listen.` for one) |
| prefer archive | deliver the archive version only for that file |
| wrong species group (owl taken as handling) | `"species": "barn owl"` |
| skip a file | `"skip": true` |

All settings, defaults and the detection logic: references/processing.md.

## One file from the command line
```
$PY $S/scripts/cleanup.py clean IN.wav OUT.wav --profile listen --set nr_db=5 --set hp=150 --report OUT.json
```
`--profile archive` for the upload version. `--set` takes any setting
(`--set 'trim_s=[2.5,41]'`).

## Crops from float originals
`$PY $S/scripts/recover_crops.py CROPS_DIR ORIGINALS_DIR OUT_DIR` finds each crop in its
original (cross-correlation), fits the gain it was exported with and writes the same stretch
from the original as 32-bit float, peaks included; `OUT_DIR/recover.csv` lists what matched.
Build the review from the recovered files; crops that did not match are used as they are.

## Sorting by eBird checklist

`python3 $S/scripts/by_checklist.py CHECKLISTS.csv OUTDIR/processed/listen DEST --observations OBS.csv`
copies each file into one folder per checklist, named by its ID (`S…`), matched by date and
time: the latest checklist of the day that started at or before the recording, or one starting up
to 15 minutes after it (`--before-min`). Unmatched files go to `_no checklist`. `DEST/index.csv`
gives minutes since the checklist started, km from its location (when the name has coordinates)
and species-name hits: check rows with a large distance or no hit, since a later checklist at
the right place can be the better home. Sort `processed/listen` for listening and
`processed/archive` when preparing uploads (`--subdir` puts a second set next to the first).

## Audacity
The user may want to do it, or finish it, in Audacity (3.7):
- **Recipe**: every build writes `OUT/audacity/<id>.md`, the same processing as Audacity menu
  steps with the exact values (`python3 $S/scripts/audacity.py recipe LISTEN.json ARCHIVE.json`).
- **Macro**: `audacity.py macro REPORT.json OUT.txt` writes the filter and normalise lines
  (import in Tools > Macro Manager).
- **Live control**: `audacity.py check | open FILE... | apply REPORT.json` through
  mod-script-pipe. It must be enabled once: Audacity > Settings > Modules > mod-script-pipe =
  Enabled, restart Audacity. Noise Reduction (needs an interactive noise profile) and Spectral
  Delete on handling bursts stay manual.
- Settings, menu paths, parameter names and scripting details: references/audacity.md.

## Reading a phone recording from its spectrogram
- **Level close to 0 dBFS, pumping between loud and quiet passages**: the phone's automatic gain
  (AGC). Normal; the level step mostly leaves these alone.
- **Strong energy below ~150 Hz in gusts**: wind on the phone's microphone. The low-cut rises to
  500 Hz, or 1 kHz in strong wind, but never above the bird's lowest note / 1.5.
- **Short broadband thumps with low-frequency weight**: handling (fingers, case, pocket). Trimmed
  at the ends, lowered in level in the archive version, low-cut locally in the listen version.
- **Sharp ceiling at ~7–8 kHz**: the phone recorded in call mode, over Bluetooth or through a
  codec. Unrecoverable ("never invent bandwidth"); the listen high-cut sits at the edge. If there
  is *nothing at all* above it (no noise floor, 50+ dB down), the sound came through the headset
  input (an external microphone), not the phone's own microphone: say so, and don't use such
  files to judge the defaults.
- **Flat tops at full scale**: hard clipping (too close or too loud). The listen version declips;
  the archive version keeps it. A 32-bit float file above 0 dBFS has lost nothing unless the
  overload happened before the converter (rounded, soft-limited tops in the waveform); then the
  listen version declips within the bird band (set `"listen.declip_force": 1` if the report
  says the peaks were kept). A file already rescaled below 0 dBFS hides both
  clues: if the peaks sound distorted, set `"listen.declip_force": 1`.
- **An external microphone into a phone** (recorder headphone out, adapter, USB-C or TRRS): the
  phone treats it as a call or headset microphone, with a ceiling near 7.4 kHz, automatic gain and
  a noise gate, and line level overloads its input (soft-limited, rounded tops). Nothing above the
  ceiling comes back; tell the user that recording on the recorder itself, or attenuating the
  signal into the phone, avoids it next time.
- **Narrow steady lines** (crickets, cicadas, engines): band-cuts in the listen version if outside
  the bird band. **Broad insect chorus**: leave it, or a high-cut if it sits above the bird.
- Very quiet files with hiss (an external microphone through a headset adapter): the gain
  raises the hiss too; light noise reduction is what helps.
More in references/practice.md (§8 on phones) and references/processing.md (known limits).

## Pitfalls
- Low-frequency detectors take **owl hoots, dove coos, bittern booms and poorwill calls for
  handling noise**. The handling test is tonality-aware and uses the species group, but check
  yellow marks on low-voiced species and never let a trim cut a call.
- In loud wind the bird band's low end can read ~86 Hz (the wind itself passes as an event), so
  the low-cut falls back to 100 Hz: safe, but set `hp` if rumble remains.
- Species words are matched in the file name with underscores and digits ignored
  (`06_00_horned_owl` = owl). Misspelled names fall through: pass `--species` or `"species"`.
- The bird band covers every sound event, including other species: filters set from it keep
  background birds. Removing other species is never done.
- Very quiet files hit the 40 dB gain cap; the hiss comes up with them.
- Keep 1–3 s of background before and after the bird for Macaulay; already tightly cropped
  files get no further trim at the start or end unless there is handling.
- The page plays all three rows at the same loudness. Where the archive version only changed the
  level, it looks and sounds like the original, and the row says so.
- Never upload the listen version to eBird/Macaulay. For xeno-canto prefer archive; a listen
  version is acceptable only with its processing note in Remarks.

## References
- references/archive-rules.md: Macaulay/eBird and xeno-canto rules with quotes and URLs, what
  each version may contain, how to declare processing.
- references/practice.md: recordist and restoration practice (filter frequencies by group,
  noise-reduction amounts, artifacts, order of operations, phone recording), with sources and
  open disagreements.
- references/audacity.md: Audacity 3.7 effects (Noise Reduction, High/Low-Pass, Notch, Filter
  Curve, Click Removal, Clip Fix, spectral editing), macros and mod-script-pipe.
- references/processing.md: what the scripts detect and decide, every setting, report fields,
  known limits.
