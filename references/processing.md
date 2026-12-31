# What the scripts detect and do, and how to tune them

All of this is in `scripts/cleanup.py`. Every setting named here can be changed per run with
`--set key=value`, or per file with `overrides.json` in `review.py` (prefix `archive.` or
`listen.` to touch one profile only).

## Terminology (say it this way to the user)

| Plain name | Filter type | Removes | Typical use here |
|---|---|---|---|
| **low-cut** | high-pass | everything **below** the cut-off | rumble, wind, handling, traffic: 100–500 Hz |
| **high-cut** | low-pass | everything **above** the cut-off | hiss and insects above the bird; distortion above a phone's band edge |
| **band-cut / notch** | band-stop | a narrow band | a steady cricket, cicada or engine tone |
| **noise reduction** | spectral gating | steady background in every band, by a few dB | hiss, steady surf or stream |

People often say "low-pass" when they mean the 100–500 Hz rumble filter. That filter is a
**low-cut = high-pass**: it lets the high frequencies (the bird) pass. Always write "low-cut
(high-pass)" and "high-cut (low-pass)" in reports, so nobody has to guess.

Audacity's "Rolloff" is dB per octave. The scripts filter forward and backward (zero phase), so
order 1 = 12 dB/octave, order 2 = 24 dB/octave (the low-cut in both versions, `hp_order`),
order 4 = 48 dB/octave (high-cut). The level at the cut-off frequency is −6 dB.

## Order of operations

archive: trim → low-cut (only if needed) → light noise reduction (only if needed) → level (bird's peak
to −3 dBFS, thumps lowered). No declipping, click repair, high-cut or band-cuts.

listen: declip → click repair → low-cut and high-cut → local low-cut on handling bursts →
band-cuts on steady tones → noise reduction → trim and fades → level.

This follows restoration practice (deepest damage first, broadband noise reduction last, the
noise profile taken after the filters) as summarised in practice.md §1.

## Detection

Run on a mono mix, on a 2048-point STFT with a 512-sample hop (46 ms / 11.6 ms at 44.1 kHz).

**Band edge** (`band_edge`): a hard upper limit of the recording chain, such as a phone's voice
path (about 7.4 kHz) or MP3 (about 16 kHz). The highest frequency where some percentile
spectrum (30th, 50th, 70th or 90th over time) drops by at least 20 dB across 600 Hz and stays
down for the next 3 kHz, and where the background (30th percentile) drops too. Several
percentiles because a noise-gated phone file shows the edge only in its loud frames, and an
overloaded one shows splatter above the edge in its loud frames. Nothing is ever rebuilt above
the edge ("never invent bandwidth"); the listen high-cut is set at the edge to remove distortion
splatter, and declipping is band-limited to it.

**Clipping** (`detect_clipping`): either ≥ 20 samples above 0 dBFS in a 32-bit float file (the
phone's limiter flattened them softly; threshold `declip_frac` × peak), or ≥ 3 flat runs of
≥ 3 samples at the peak (hard clipping). A full-band float file above 0 dBFS has lost nothing:
it is only brought down by the level step. Declipping runs only with room above the content:
a chain edge below 0.4 × sr (phone voice path) sets the band limit; otherwise the bird band does
(`max(6 kHz, top of the bird band × 1.3)`, at most 0.45 × sr). An edge at ≥ 0.4 × sr is the
converter's own anti-alias filter, not room: a full-band file that was overloaded before the
converter is declipped within the bird band when that edge shows (it is not looked for above
0.9 × Nyquist; otherwise such a file counts as "nothing lost" unless `declip_force=1`). A file whose soft-limited peaks were later rescaled
below 0 dBFS shows neither clue (no samples over full scale, no flat tops), so peak > 1 alone
cannot be relied on: `declip_force=1` treats every sample above `declip_frac` × peak as clipped.

**Clicks** (`detect_clicks`): samples that an order-24 AR model cannot predict, more than
`click_k` (12) robust sigmas above the local residual, lasting at most `click_max_ms` (3 ms), not
next to clipped peaks. If there are more than `click_max_rate` (2) per second they are a sound
type (insect ticks, rain, bill snaps, overload crackle) and are left alone.

**Bird band** (`event_band`): frames are scored by how far they rise above the per-frequency
background ("whitened" energy above 150 Hz). The top `event_frac` (15 %) are events, the bottom
40 % background. Frames with clipping, clicks, handling, digital silence, or a low band that
dominates (wind gusts) are left out. A frequency belongs to the band when the event spectrum is
`snr_db` (6 dB) above the background and within `band_rel_db` (45 dB) of the strongest event
frequency. The band covers **all** sound events, background species included, so filters set
from it do not cut other birds.

**Handling** (`handling_frames`): the low band (20 Hz to `lf_top`) is `handling_db` (18 dB)
above its median, `handling_ratio_db` (6 dB) stronger relative to the bird band than usual,
within `handling_min_rel_db` (−10 dB) of the bird band (audible), and not tonal (peak-to-mean
below `handling_tonal_db`, 14 dB). `lf_top` is 150 Hz, lower for low-voiced groups (80 Hz for
owls and doves) and never above the bird's lowest frequency / 1.5. The tonality test and the
low `lf_top` are what keep owl hoots, dove coos and poorwill calls from being taken for handling:
the prototype that lacked them trimmed real calls.

**Steady tones** (`steady_tones`): peaks of the background spectrum at least `tone_db` (10 dB)
above the local floor (1.2 kHz median), narrower than `tone_max_bw` (700 Hz), present in at
least `tone_steady` (80 %) of frames. A tone inside the bird band is reported but **not cut**
(`notch_in_band=0`): on a catbird file a "steady" 4.7 kHz line turned out to recur with the song,
and the cut left a dark stripe through every phrase. Broad insect choruses (wider than 700 Hz)
are not tones: use a high-cut below them if they sit above the bird, or leave them.

**Noise profile** (`quiet_stretches`): the `profile_n` (3) quietest `profile_s` (1 s) stretches
inside the kept part, in the band left after filtering, avoiding handling, clicks and clipping.
Shown as green bars on the review page.

## Decisions

**Low-cut (high-pass)**
- listen: `min(cap, lowest band frequency / hp_margin)` clamped to `hp_min`–`hp_max`
  (100–500 Hz); `hp_default` 250 Hz when the band cannot be measured. `hp_margin` 1.5 keeps the
  cut-off ≥ 0.6 octave below the bird (< 1 dB loss at its lowest note).
- archive: the same rule, 24 dB/octave, only if the band below the cut-off is `hp_need_db`
  (10 dB) louder than the bird band. Macaulay's guide suggests ≤ 250 Hz; the default allows up to
  `hp_max` 500 Hz, because wind on phone recordings reaches higher.
- wind: `wind_db` = density of 20–150 Hz against the bird band (outside handling). At
  `hp_wind_db` (15 dB) or more, both versions may go up to `hp_wind_max` (1 kHz), still never
  above the bird's lowest frequency / `hp_margin`.
- `cap` comes from the species group in `SPECIES_GROUPS` (matched in the file name or
  `--species`; underscores and digits count as spaces, so `06_00_horned_owl` is an owl): owls, doves and pigeons, bitterns and herons, cracids/tinamous/grouse 100 Hz;
  large non-passerines 120 Hz; nightjars and potoos 150 Hz; motmots, cuckoos, toucans, trogons
  200 Hz. Literature fundamentals: Eurasian Bittern boom about 150 Hz, Ruffed Grouse drumming
  below 100 Hz, cassowary 23–32 Hz, Ring Dove coo about 600 Hz (practice.md §2). For cassowaries
  or grouse drumming set `--set hp=0`.

**High-cut (low-pass), listen only**: `max(lp_min, highest band frequency × 1.25, + 500 Hz)` if
that is below 85 % of the edge or Nyquist; else the band edge for band-limited files; else
none. `lp_min` 8 kHz: a 4 kHz high-cut on a trogon singing at 1.1–2 kHz was heard as
distorted (it removes the harmonics that give the timbre, and a steep 48 dB/oct cut rings), so
never lower, even by hand, unless the user asks for it. Band-limited files (call-mode, 7.4 kHz) keep their edge; an
"edge" below `lp_edge_min` (7 kHz; call-mode edges measured 7.0–7.8 kHz) is a noise gate over a quiet file, not a codec limit, and is
ignored for the high-cut (it put 1.7–5.2 kHz cuts on six gated files). Archives never get a high-cut (Macaulay rates "everything above 2 kHz
removed" one star).

**Handling repair, listen only**: inside the kept part, a local low-cut at
`min(handling_hp_max, lowest band frequency / 1.5)` is cross-faded in (about 100 ms fades) during
each burst. Ducking the whole signal was tried first and left audible holes in the background.
Skipped when it would not be clearly above the global low-cut.

**Band-cuts, listen only**: a zero-phase bell cut (signal minus part of its band-pass) at each
steady tone outside the bird band, depth = prominence + 3 dB, at most 24 dB, so the tone ends near
the background rather than in a hole.

**Noise reduction**: listen 6 dB on every file, raised to 9 dB (`nr_strong_db`) when the bird is
less than `nr_strong_below` (15 dB) above its background and the 9 dB result adds no graininess
(otherwise it falls back to 6 dB): 14 of 28 phone test files, graininess 0.06–0.54 dB against a
1.5 dB limit. Archive 3 dB (`archive.nr_db`), only when the
bird band's events are less than `nr_need_db` (25 dB) above its background (`event_bg_db` in the
report), i.e. where the background is audible: 23 of 28 phone test files. Macaulay's rules allow
none; this light pass is a deliberate, declared departure. `"archive.nr_db": 0` turns it off.
`noisereduce` in stationary mode with the profile above.
`nr_db` is on the Audacity scale: noise bins are multiplied by 10^(−dB/20), so 6 dB = ×0.5
(`prop_decrease = 1 − 10^(−dB/20)`). Default 6 dB (user preference 5–7 dB; recordists advise
3–6 dB, under 10 dB). `nr_passes=2` allows a second light pass, kept only if the background
"graininess" (spread of the log spectrum over time and frequency in background frames, a
musical-noise proxy) grows by less than `nr_artifact_db` (1.5 dB). `nr_std` (1.5) is the
threshold above the noise profile, in standard deviations; `nr_freq_smooth_hz` (300) and
`nr_time_smooth_ms` (60) smooth the mask, which is what keeps it from sounding watery. The
report gives each pass's graininess change and background change (≈ −5.5 dB for one 6 dB pass).

**Level**: set by the bird. Samples in handling bursts and around clicks are excluded; the
archive's reference is the remaining peak, the listen version's the remaining 99.95th percentile,
brought to `target_db` (−3 dBFS; right for ~95 % of the test files). Thumps or
clicks that then exceed `level_ceil_db` (−1 dBFS) get a smooth local gain reduction (20 ms hold,
10 ms ramps), reported as "N handling thump(s) lowered by up to X dB". If the background (RMS of
the background frames) would sit above `bg_max_db` (−24 dBFS), the target is lowered by up to
`bg_max_cut_db` (6 dB): 2 of 28 phone test files. The listen version keeps a soft limiter above
−1.9 dBFS. Gain is capped at `max_gain_db` (40 dB); `background_dbfs` in the report gives the
final background level. Very quiet phone files get loud hiss when amplified (practice.md §8); that
is the main reason to keep the light noise reduction in the listen version.

**Suggested trim** (`suggest_trim`, used by the review page): notes that rise `note_db` above the
other frequencies at that moment (so not thumps or wind), at 800 Hz or higher unless the species is
low-voiced; the band where they stand out most is the target bird. Strong notes less than
`trim_join_s` (5 s) apart, without loud noise between them, form a passage; the passage with most
notes and fewest thumps is kept with up to `trim_pad_s` (1.5 s) on each side. A louder other species
or a faint target can win or lose: the user checks it on the page.

**Trim** (outer limits of the suggestion, and the only trim of `cleanup.py clean`): clusters of handling frames or digital silence touching each end, at most
`trim_max_s` (4 s) and `trim_max_frac` (25 %) per end, plus `trim_margin_s`. Never inside the
recording. `trim_s=[start, end]` (seconds) replaces the automatic trim, for example after review
feedback. 30 ms fades. Macaulay wants a few seconds of background before and after the bird:
the scripts never trim into it, but check files that were already cropped tightly.

## Things it does not do (on purpose)

- No spectral editing of single events (a cough, a car): do it by hand in Audacity on the listen
  version only (audacity.md §5), and declare it.
- No de-reverberation, no AI tools, no bandwidth extension, no splicing.
- No removal of other species, rain or broad insect choruses in either profile.

## Reading the report (`reports/<id>_<profile>.json`)

`band_edge`, `clipping`, `bird_band`, `species_group`, `hp`/`lp` (`hz`, `why`), `handling`,
`clicks`, `tones` (`f0`, `bw`, `prom_db`, `in_bird_band`, `cut_db` if cut), `noise_profile`,
`nr_passes`, `trim`, `gain_db`, `done` (what was applied, in order) and `processing_note` (the
text to paste into eBird media notes or xeno-canto Remarks).

## Known limits

- In loud wind, or on overloaded files, the bird band's low end can read about 86 Hz (wind or
  distortion passes as an event), so the low-cut falls back to 100 Hz: safe, but not adaptive.
  Set `hp` by hand if rumble remains.
- The 28 phone recordings had been cropped and exported by hand before tuning. Measured: no
  low-cut (20–60 Hz rumble 5–30 dB above the 1–3 kHz floor), no high-cut, no noise-reduction
  gaps, no fades, only 4 of 30 peaking at 0 dBFS; one file (Maya antthrush) had a low-cut. So
  they were near-raw, and the skill's low-cut, noise reduction and level all still apply to such exports.
- Defaults were tuned on 28 phone recordings (built-in microphone, 16-bit, Mexico 2026); files
  from an external microphone through an adapter behaved differently (call-mode band limit,
  overload, hiss) and were left out of the calibration. Two of them had been filed with the phone
  recordings; they gave themselves away by having *nothing* above 7.5 kHz (the 1–3 kHz band
  52–70 dB above 15–18 kHz), where a phone's own microphone always keeps a noise floor (6–36 dB).
- Broad insect choruses that pulse count as events, so the high-cut stays above them. Use
  a band-cut or stronger noise reduction rather than a high-cut below 8 kHz.
- Knocks, taps and rustle that light up every frequency count as events too, and keep the
  high-cut far above the song (trogon: song 1.1–2 kHz, band read up to 11 kHz, so 3–12 kHz hiss
  stayed). Excluding broadband frames or using a median event spectrum broke other files
  (swallow notes are broadband; several bands vanished). The 8 kHz floor limits the harm.
- Very quiet files (peak below −30 dBFS) hit the 40 dB gain cap, and their hiss comes up with
  them; the light noise reduction helps only partly. Lower `target_db` for listening if it hisses.
- Crops exported at 16-bit from 32-bit float originals have their over-0-dBFS peaks hard-clipped.
  On one batch of 127 external-microphone recordings, 117 were recovered from the originals with
  `recover_crops.py`; do that before cleaning whenever the originals exist.
- An external microphone into a phone's headset input (recorder headphone out → adapter → phone):
  call-mode ceiling near 7.4 kHz, automatic gain, noise gate, and line level overloaded the input
  (float peaks up to +4 dBFS with rounded, soft-limited tops). Detected as a band edge plus
  clipping; the listen version declips below the edge.
- The click detector can flag woodpecker taps or bill snaps on a quiet background; check the
  white marks on the review page and set `listen.declick=0` if needed.
