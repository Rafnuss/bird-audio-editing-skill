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
order 1 = 12 dB/octave (the archive's gentle low-cut), order 2 = 24 dB/octave (listen low-cut),
order 4 = 48 dB/octave (high-cut). The level at the cut-off frequency is −6 dB.

## Order of operations

archive: trim → gentle low-cut (only if needed) → peak −3 dBFS. Nothing else.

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
it is only brought down by the level step. Declipping runs only with room above the content
(a band edge, or hard flat tops).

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
- archive: the same rule capped at 250 Hz, 12 dB/octave, and only if the band below the
  cut-off is `hp_need_db` (10 dB) louder than the bird band (Macaulay: filter only when low
  noise masks the bird, at 250 Hz or less).
- `cap` comes from the species group in `SPECIES_GROUPS` (matched in the file name or
  `--species`): owls, doves and pigeons, bitterns and herons, cracids/tinamous/grouse 100 Hz;
  large non-passerines 120 Hz; nightjars and potoos 150 Hz; motmots, cuckoos, toucans, trogons
  200 Hz. Literature fundamentals: Eurasian Bittern boom about 150 Hz, Ruffed Grouse drumming
  below 100 Hz, cassowary 23–32 Hz, Ring Dove coo about 600 Hz (practice.md §2). For cassowaries
  or grouse drumming set `--set hp=0`.

**High-cut (low-pass), listen only**: `max(lp_min, highest band frequency × 1.25, + 500 Hz)` if
that is below 85 % of the edge or Nyquist; else the band edge for band-limited files; else
none. `lp_min` 3 kHz. Archives never get a high-cut (Macaulay rates "everything above 2 kHz
removed" one star).

**Handling repair, listen only**: inside the kept part, a local low-cut at
`min(handling_hp_max, lowest band frequency / 1.5)` is cross-faded in (about 100 ms fades) during
each burst. Ducking the whole signal was tried first and left audible holes in the background.
Skipped when it would not be clearly above the global low-cut.

**Band-cuts, listen only**: a zero-phase bell cut (signal minus part of its band-pass) at each
steady tone outside the bird band, depth = prominence + 3 dB, at most 24 dB, so the tone ends near
the background rather than in a hole.

**Noise reduction, listen only**: `noisereduce` in stationary mode with the profile above.
`nr_db` is on the Audacity scale: noise bins are multiplied by 10^(−dB/20), so 6 dB = ×0.5
(`prop_decrease = 1 − 10^(−dB/20)`). Default 6 dB (user preference 5–7 dB; recordists advise
3–6 dB, under 10 dB). `nr_passes=2` allows a second light pass, kept only if the background
"graininess" (spread of the log spectrum over time and frequency in background frames, a
musical-noise proxy) grows by less than `nr_artifact_db` (1.5 dB). `nr_std` (1.5) is the
threshold above the noise profile, in standard deviations; `nr_freq_smooth_hz` (300) and
`nr_time_smooth_ms` (60) smooth the mask, which is what keeps it from sounding watery. The
report gives each pass's graininess change and background change (≈ −5.5 dB for one 6 dB pass).

**Level**: archive: peak to −3 dBFS (Macaulay). listen: the 99.95th percentile to −3 dBFS with a
soft limiter above −1.9 dBFS, so a single click or thump does not set the level; gain is capped at
`max_gain_db` (40 dB). Very quiet phone files get loud hiss when amplified (practice.md §8); that
is the main reason to keep the light noise reduction in the listen version.

**Trim**: clusters of handling frames or digital silence touching each end, at most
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

- On overloaded or AGC-pumped phone files the bird band's low end often reads about 86 Hz
  (distortion products in loud frames), so the low-cut falls back to 100 Hz: safe, but not
  adaptive. Set `listen.hp` by hand if rumble remains.
- Broad insect choruses that pulse count as events, so the high-cut stays above them. Use
  `listen.lp` (for example 3500 for a poorwill under a 4–7 kHz chorus).
- Very quiet files (peak below −30 dBFS) hit the 40 dB gain cap.
- The click detector can flag woodpecker taps or bill snaps on a quiet background; check the
  white marks on the review page and set `listen.declick=0` if needed.
