# Uploading recordings to eBird checklists (Claude in Chrome)

Checked on ebird.org, December 2026, while signed in as the user. Uploading publishes the
recording to eBird and the Macaulay Library: **ask the user before each upload batch** and
upload only the files they approved.

## Which file

Upload the **archive** version (`processed/archive/`), never the listen version: Macaulay asks
for unrestored audio, and its own player normalises the web copy. Since January 2026 eBird
normalises every new upload's web copy (and spectrogram) so that the peak sits at -3 dBFS; the
original file is kept as uploaded. Trimming still matters: a thump at the start becomes the peak.

Limits on the page: WAV preferred (MP3, M4A accepted), at most 500 MB, at least 44.1 kHz and
16-bit, up to 10 audio files per species per checklist. The Chrome extension's `file_upload`
takes at most **10 MB per call**: larger files (24-bit WAV longer than about 75 s) must be dragged
in by the user, or sent alone.

## Page and inputs

- Manage Media: `https://ebird.org/checklist/<S…>/media` (the "Add Media" link on the checklist).
- One `input[type=file]` (multiple, hidden) per row: first the three checklist-media rows
  (Habitat/Soundscape, Experience, Other animals), then one per species in checklist order.
  Do not click "Add Media" (it opens the native file picker); find the row's input with
  `find`/`read_page` and pass it to `file_upload`.
- A recording goes on the species it documents (the focal species). Background species are tagged
  afterwards under "Additional Species" (only species on the checklist can be chosen). A species
  that is not on the checklist must be added with "Edit Species" first; ask the user.

## After the upload (same page, select the asset)

Fields documented by eBird (support article 48001064365, "tagging media"):
- **Sounds**: song, call, flight call, dawn song, duet, mechanical. Only when sure.
- **Playback**: "Used" if playback (or imitation) preceded or accompanied the recording.
  The checklist's observation details may say "Responding to playback".
- **Additional Species**: other audible species.
- **Behaviors**, **Age/Sex**: optional.
- **Equipment** (audio): recorder, microphone, accessory that affects the sound (e.g. parabola).
  Enter once and use "Apply equipment to all recordings on this checklist". Windscreens, apps and
  mounts are not listed.
- **Comments**: the media note. Use the `processing_note` from `notes.csv` (archive), preceded by
  any note on the recording chain.

## Workflow

1. Build the plan: `by_checklist.py` (folders + `index.csv`), then one row per file with the
   checklist, focal species (confirm the species hint by name), archive path, size and comment.
2. Show the user the plan for one checklist; upload only after a clear yes.
3. Per checklist: open Manage Media, upload each file onto its species' input, wait for the
   upload to finish, select each new asset, fill Comments, Sounds, Playback, Additional Species,
   then Equipment once for the checklist. Click "Done" only when all assets show as saved.
4. Report what was uploaded (checklist, species, file) and anything skipped (size, species missing).
