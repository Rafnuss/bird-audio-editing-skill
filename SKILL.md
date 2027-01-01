---
name: bird-audio-editing
description: Edit bird sound recordings (WAV, typically made with a phone) conservatively and review the result by ear. Use when asked to import Merlin recordings from an Android phone; to clean, denoise, filter, edit, "improve" or "make nicer" bird sound or audio recordings; to remove hiss, rumble, wind, handling noise, clicks, clipping or insect/cricket tones; to set a low-cut (high-pass, the "100–500 Hz filter") or high-cut (low-pass); to prepare recordings for eBird / Macaulay Library or xeno-canto upload or check what processing they allow; to compare original and processed versions with spectrograms; to diagnose a recording from its spectrograms (phone AGC, wind, handling, call-mode band limit, clipping); or to get Audacity steps, macros or live Audacity control for bird audio.
---

# Bird audio editing

One processed version per recording, written next to (never over) the original, for uploads and
listening alike. It is a light touch: declip, click repair, adaptive low-cut 100–500 Hz (1 kHz in
strong wind, always below the bird), high-cut above the bird, band-cuts on steady insect tones
outside the bird band, local low-cut on handling bursts, light noise reduction (6 dB; 9 dB when the
bird is less than 15 dB over the hiss and the result stays clean), trim around the bird, level.

eBird / Macaulay Library asks for less than this (no noise reduction, no removal of insects) and
may tag a recording "Over-edited"; the processing is declared with each upload. Rules and sources:
references/archive-rules.md.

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
4. **Noise reduction is light**: 6 dB on the Audacity scale (5–7 dB; 9 dB on hissy files if no
   graininess appears). A second pass only if the first is clean. Listen for watery, warbling or "underwater" artifacts and for a bird that
   loses its soft notes or reverb tail. Less is better than more.
5. **Declare the processing** with the upload: on eBird, per recording in Manage Media (the media
   comments field of each asset); on xeno-canto, in Remarks. The text is the media note
   on the review page (each step that changes the sound, without the trim), then in `accepted.csv`.
6. **The user judges by ear** on the review page before anything is delivered.
7. **Level: the bird to −3 dBFS** (99.95th percentile) is the starting point (right for ~95 % of files).
   Handling thumps and clicks do not count; if they would then pass −1 dBFS they are lowered
   locally. A very loud background lowers the target by up to 6 dB. Anything else is a per-file
   `target_db` override after review.

## Terminology (use these words with the user)
**low-cut = high-pass**: removes everything below the cut-off (rumble, wind, handling, traffic).
People often call the 100–500 Hz rumble filter a "low-pass"; it is a low-cut. **high-cut =
low-pass**: removes everything above (hiss, insects above the bird). **band-cut / notch =
band-stop**: one narrow band (a steady cricket or engine tone). Write "low-cut (high-pass)" and
"high-cut (low-pass)" so nobody has to guess.

`S` = this skill's folder (`~/.claude/skills/bird-audio-editing`) in the commands below.

## Import from the phone
Merlin on Android saves its recordings in `Music/Merlin`. Name them with the species in Merlin
first: the species is read from the file name.

1. `python3 $S/scripts/import_phone.py copy DEST` copies the recordings DEST does not hold yet and
   checks each copy against the phone (SHA-256). "NOT COPIED, name used by a different recording":
   rename it in Merlin and copy again, or use one DEST per phone.
2. `python3 $S/scripts/import_phone.py delete DEST` lists the recordings with an identical copy in
   DEST, and their size. **Show the user the number, size and list, say that deleting is permanent
   and that the copy in DEST will be the only one, and ask.** Ask at every import: an earlier yes
   does not count.
3. Only after a yes: the same command with `--yes`.

To delete only some of them (those already on eBird), give as DEST a folder with just those files.

It needs `adb` (`brew install --cask android-platform-tools`) and USB debugging: on the phone,
Settings > About phone > tap *Build number* seven times, then System > Developer options > *USB
debugging*, and accept the computer when the phone asks. DEST is the source folder of the workflow
below: never process into it.

## Workflow
Python runs through uv:
`PY="uv run --with numpy --with scipy --with soundfile --with noisereduce --with matplotlib python"`.

1. **Inputs and output folder.** List the files (WAV/FLAC; mono or stereo; any rate or bit
   depth, kept on output). Choose an output folder outside the source. Ask which recordings if
   there are many; about 10 open at a time works well. If the files are crops the user exported
   at 16/24-bit from 32-bit float originals, ask for the originals and recover the crops first:
   the export hard-clipped peaks the originals still hold (see "Crops from float originals").
2. **Look first** (optional, for one or two files): `$PY $S/scripts/cleanup.py analyze FILE.wav`.
   Tell the user what it found in plain words: band edge (chain limit), clipping, bird band,
   handling bursts, clicks, steady tones, proposed low-cut and high-cut.
   For recordings that go to eBird, get the user's checklists of those days first (see "The user's eBird checklists").
3. **Put recordings on the page**: `$PY $S/scripts/review.py add OUT FILE... --open 10 [--title "…"] [--checklists OUT/ebird] [--recorder "Google Pixel 9a"]` (5–20 s per file, 4 at a time). Files already in OUT are skipped, so the same command with the whole folder tops the page up. Layout of OUT: the script's docstring.
4. **Serve it** in the background: `python3 $S/scripts/review.py serve OUT --port 8791`, and give the URL. It runs until stopped and the page updates itself. In the Claude desktop app, a `.claude/launch.json` entry that runs this command can be opened with `preview_start`. The page plays original / processed at the same loudness (keys 1/2 switch at the same moment, X toggles), with overlays for trim, clipping (red), clicks (white), handling (yellow), noise profile (green), bird band and filter lines. Each card suggests a species (from the file name), the checklist running at that time and a trim around the best passage of the most prominent bird; the user corrects them and fills in what they know of eBird's media fields (media note, additional species, sounds, playback, behaviors, rating, equipment). Never guess a field the user left empty. *Check with BirdNET* on a card lists what BirdNET hears in the original inside the trim, among the species expected at the chosen checklist's place and date, in about 5 s (`scripts/birdnet_check.py`; on this computer, nothing is sent; the first use downloads the 350 MB model). It runs only on the user's click and is only a hint: the user chooses the species.
5. **Wait for decisions**: run `python3 $S/scripts/review.py wait OUT` in the background. It ends when the user has decided on something and prints one JSON line per recording: `id`, `file`, `decision`, `species`, `checklist`, `trim`, `tags` (chips), `note` and the eBird fields. Handle each recording on its own, then wait again; nobody waits for the rest of a batch. After an interrupted session, `wait OUT --again` also prints the decisions that were not handled.
6. **Handle each one**, its comment and chips first, whatever the decision. Put them in `OUT/overrides.json` (table below; the record of the manual decisions) and look at the result on a spectrogram. Comments about the species, or about the page, are not processing.
   - **change**: `$PY $S/scripts/review.py redo OUT ID...`. The card comes back as the next iteration, with the trim the user set.
   - **accept**: `$PY $S/scripts/review.py finish OUT ID...`, which applies `overrides.json`, writes `OUT/accepted/<file>` cut at the user's trim and adds it to `OUT/accepted.csv`, with a media note for the final processing unless the user wrote one. Then upload it (7). If the comment cannot be applied as asked, `redo` instead and say why.
   - **skip**: `finish` too; it only leaves the page.
   Afterwards top the page up with `add … --open 10`, and say in a line or two what was done.
7. **Upload to eBird** (it publishes the recording; only when the user said that accepted recordings are to be uploaded): in the user's Chrome, `https://ebird.org/checklist/<S…>/media`. Check first that the species has no recording of the same moment; if it has, ask. If the species is not on the checklist, ask. Give the file to the species' own `input[type=file]` (do not click *Add Media*; at most 10 MB per call), select the new recording, and fill each field that `accepted.csv` has. Before typing, click the field and check that it has the focus: otherwise the keys are shortcuts, and a digit sets a star rating that cannot be cleared. A field is saved when you leave it (Tab). The rating takes a click on the star itself, not on its radio button. Reload the page and check that the recording, note and fields were saved. Deleting a recording on eBird is permanent and needs its own yes; upload the replacement first.

### Feedback → overrides
`overrides.json` keys match a substring of the file name (`"*"` = all files).

| Feedback chip | Override |
|---|---|
| too much noise reduction / watery / artifacts | `"nr_db": 4` (or 0 to switch it off) |
| more noise reduction | `"nr_db": 9`; on a hissy recording, which already gets 9: `"nr_passes": 2` (second pass kept only if clean) |
| low-cut too high | `"hp": <lower Hz>`; check the bird's lowest note on the spectrogram |
| rumble / wind still there | `"hp": <higher Hz>` (above 500 Hz is fine for high-voiced birds), never above the bird's lowest note / 1.5 |
| high-cut too low | `"lp": <higher Hz>` or 0 |
| hiss or insects above the bird | `"nr_db": 9` or a band-cut; `"lp"` not below 8000 (lower dulls the song) |
| tone cut hurts the bird | `"notch": 0` |
| handling still audible | `"handling_db": 14`; at the ends, a shorter trim on the page (the user's trim wins over `"trim_s"`, which only sets the first suggestion) |
| a single thump or tick to remove | `"quiet_s": [[start, end]]` in seconds, ending before the next note: lowered to the background, nothing cut |
| a stretch to take out (walking, talking) | `"cut_s": [[start, end]]`, `"cut_gap_s": 1.5`: replaced by that much silence, and named in the media note |
| a low voice under insects or frogs (scops owl) | `"species"` for the group, `"hp": 500, "lp": 4000, "nr_db": 5, "notch": 0`. Never a narrow band around the call: it sounds fake |
| a second clip for another species in the same recording | copy the original, outside OUT, as `<same name> <Species>.wav`, give that name its own `"focal"`, `"trim_s"`, `"hp"`, `"lp"`, and `add` it: a card of its own |
| species typed in a comment (unknown sound: `bird sp.`) | `"focal": "bird sp."` |
| clicks left / bird notes damaged as clicks | `"click_k": 9` / `"declick": 0` |
| distorted peaks but no clipping detected | `"declip_force": 1` (declips above 0.88 × peak; for soft-limited files rescaled below 0 dBFS) |
| too quiet / too loud | `"target_db": -1` / `-6` |
| wrong species group (owl taken as handling) | `"species": "barn owl"` |

All settings, defaults and the detection logic: references/processing.md.

## One file from the command line
```
$PY $S/scripts/cleanup.py clean IN.wav OUT.wav --set nr_db=5 --set hp=150 --report OUT.json
```
`--set` takes any setting
(`--set 'trim_s=[2.5,41]'`).

## Crops from float originals
`$PY $S/scripts/recover_crops.py CROPS_DIR ORIGINALS_DIR OUT_DIR` finds each crop in its
original (cross-correlation), fits the gain it was exported with and writes the same stretch
from the original as 32-bit float, peaks included; `OUT_DIR/recover.csv` lists what matched.
Build the review from the recovered files; crops that did not match are used as they are.

## The user's eBird checklists
The list of checklists comes from the user's own eBird pages, in their signed-in Chrome; the API only reads each one by its number. Never list them by region through the API: it stops at 200 checklists per region and day, and leaves out some of the user's without an error.

1. On any `ebird.org` tab, run one of these (JavaScript tool). The days are those of the recordings, plus the day before for a recording made before 06:00.
   - **My eBird** (default, every checklist):
     ```js
     const days = ['2026-11-22', '2026-11-24'], n = {}, all = new Set();
     for (const day of days) {
       const [y, m, d] = day.split('-').map(Number);
       const page = new DOMParser().parseFromString(await (await fetch(`/mychecklists?year=${y}&m=${m}&d=${d}&currentRow=1&rowsPerPage=200`)).text(), 'text/html');
       const s = new Set([...page.querySelectorAll('a[href*="/checklist/S"]')].map(a => a.pathname.match(/\d+/)[0]));
       n[day] = s.size; s.forEach(x => all.add(x));
     }
     window.ids = [...all]; ids.length + ' ' + JSON.stringify(n)
     ```
   - **A trip report**, when the user gives its link (number 123456 here; it also has the checklists of the other people on the trip):
     ```js
     window.ids = (await (await fetch('/tripreport-internal/v1/checklists/123456')).json()).filter(c => days.includes(c.isoObsDate.slice(0, 10))).map(c => c.subId.slice(1)); ids.length
     ```
2. Read the numbers with `ids.slice(0, 90).join(' ')`, then `ids.slice(90, 180)…`: the tool cuts an answer at 1000 characters.
3. `python3 $S/scripts/ebird_checklists.py OUT/ebird ID...` (key in `EBIRD_API_KEY`) writes times, places and species. It replaces the files, so give the numbers of all the days still to review.

## Sorting by eBird checklist

`python3 $S/scripts/by_checklist.py CHECKLISTS.csv OUTDIR/accepted DEST --observations OBS.csv`
copies each file into one folder per checklist, named by its ID (`S…`), matched by date and
time: the latest checklist of the day that started at or before the recording, or one starting up
to 15 minutes after it (`--before-min`). Unmatched files go to `_no checklist`. `DEST/index.csv`
gives minutes since the checklist started, km from its location (when the name has coordinates)
and species-name hits: check rows with a large distance or no hit, since a later checklist at
the right place can be the better home.

## Audacity
The user may want to do it, or finish it, in Audacity (3.7):
- **Recipe**: every build writes `OUT/audacity/<id>.md`, the same processing as Audacity menu
  steps with the exact values, without stretches marked by hand (`quiet_s`, `cut_s`) (`python3 $S/scripts/audacity.py recipe REPORT.json`).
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
  at the ends, low-cut locally and lowered in level inside.
- **Sharp ceiling at ~7–8 kHz**: the phone recorded in call mode, over Bluetooth or through a
  codec. Unrecoverable ("never invent bandwidth"); the high-cut sits at the edge. If there
  is *nothing at all* above it (no noise floor, 50+ dB down), the sound came through the headset
  input (an external microphone), not the phone's own microphone: say so, and don't use such
  files to judge the defaults.
- **Flat tops at full scale**: hard clipping (too close or too loud). Declipped. A 32-bit float file above 0 dBFS has lost nothing unless the
  overload happened before the converter (rounded, soft-limited tops in the waveform); then it
  is declipped within the bird band (set `"declip_force": 1` if the report
  says the peaks were kept). A file already rescaled below 0 dBFS hides both
  clues: if the peaks sound distorted, set `"declip_force": 1`.
- **An external microphone into a phone** (recorder headphone out, adapter, USB-C or TRRS): the
  phone treats it as a call or headset microphone, with a ceiling near 7.4 kHz, automatic gain and
  a noise gate, and line level overloads its input (soft-limited, rounded tops). Nothing above the
  ceiling comes back; tell the user that recording on the recorder itself, or attenuating the
  signal into the phone, avoids it next time.
- **Narrow steady lines** (crickets, cicadas, engines): band-cuts if outside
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
- Keep 1–3 s of background before and after the bird; already tightly cropped
  files get no further trim at the start or end unless there is handling.
- The page plays both rows at the same loudness.

## References
- references/archive-rules.md: Macaulay/eBird and xeno-canto rules with quotes and URLs, and how
  to declare processing.
- references/practice.md: recordist and restoration practice (filter frequencies by group,
  noise-reduction amounts, artifacts, order of operations, phone recording), with sources and
  open disagreements.
- references/audacity.md: Audacity 3.7 effects (Noise Reduction, High/Low-Pass, Notch, Filter
  Curve, Click Removal, Clip Fix, spectral editing), macros and mod-script-pipe.
- references/processing.md: what the scripts detect and decide, every setting, report fields,
  known limits.
