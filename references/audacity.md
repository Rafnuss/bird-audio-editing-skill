# Audacity 3.7.9 (macOS) — effects, macros and mod-script-pipe for cleaning bird recordings

**How the skill uses this:** `scripts/audacity.py recipe` turns a report into these menu steps with the detected values; `macro` writes the parameterisable steps (filters, Filter Curve band-cuts, Normalize) as a macro; `open` / `apply` drive a running Audacity through mod-script-pipe. Noise Reduction always stays a manual two-step job (section 7b).

Research date: 2026-12-08, for Audacity 3.7.9 on macOS (checked against the installed app and the source at tag Audacity-3.7.9).

How each fact was checked (tags used below):

- **[M]** Audacity Manual, manual.audacityteam.org. It now serves the development manual (built 2026-09-02, so 3.7.x).
- **[SUP]** support.audacityteam.org (au3 pages).
- **[SRC]** Audacity source at git tag `Audacity-3.7.9` on GitHub.
- **[NY]** Nyquist plug-in files bundled with the installed app, in `/Applications/Audacity.app/Contents/plug-ins/*.ny`. These hold the exact control names, defaults and ranges.
- **[LOC]** Local files in `~/Library/Application Support/audacity/`.
- **[F]** Audacity forum.
- **[INF]** My own inference from the source, not tested against a running Audacity. Treat as unverified.

Where the online Scripting Reference disagrees with the 3.7.9 code, the code wins. This is flagged each time.

---

## 1. Noise Reduction

**Menu:** Effect > Noise Removal and Repair > Noise Reduction. Repeat the last settings with Cmd+R (Effect > Repeat Noise Reduction). [M]

**Two steps:** [M]
1. Select a stretch of noise only, open the effect, and click **Get Noise Profile**. The dialog closes and the audio is not changed.
2. Select the audio to clean, open the effect again, set the controls and click OK.

**Dialog controls.** Labels and ranges come from `src/effects/NoiseReduction.cpp` [SRC]. Defaults come from `NoiseReductionBase.cpp` [SRC] and the manual [M].

| Control (dialog label) | Unit | Range | Default | What it does |
|---|---|---|---|---|
| Step 1: **Get Noise Profile** (button) | – | selection of at least 2048 samples (about 0.05 s at 44.1 kHz) [M] | – | Learns the noise spectrum from the selection. The profile is held in memory only and is lost when Audacity quits [M]. |
| **Noise reduction (dB):** | dB | 0–48 (slider steps of 1) | 6 | How far the parts judged to be noise are turned down. |
| **Sensitivity:** | none | 0.01–24.00 | 6.00 | How much of the audio counts as noise. Higher values treat more of the audio as noise. |
| **Frequency smoothing (bands):** | bands | 0–12 | 6 | Spreads the reduction across neighbouring frequency bands. 0 turns it off. |
| **Noise:** **Reduce** / **Residue** (radio buttons) | – | – | Reduce | Reduce removes the noise. Residue outputs only what would be removed, so you can audit the damage. "Isolate" is compiled out in 3.7.9 [SRC]. |
| Preview / OK buttons | – | – | – | – |

The manual says one frequency band is the sample rate divided by 2048, for example 21.5 Hz at 44.1 kHz [M].

Time smoothing is fixed at 20 ms attack and 100 ms release and cannot be changed [M][SRC]. The advanced settings (window type, window size 2048, 4 steps per window, discrimination method) are compiled out of the 3.7.9 dialog [SRC].

**Where the settings are stored.** The last-used dialog values are kept in `~/Library/Application Support/audacity/audacity.cfg` under `[Effects/NoiseReduction]`. The keys are `Gain` (= Noise reduction dB), `Sensitivity`, `FreqSmoothing`, `ReductionChoice`, `AttackTime` and `ReleaseTime` [SRC].

**How the dB value maps to attenuation (from the source, `NoiseReductionBase.cpp`)** [SRC]
- Each FFT bin judged to be noise is multiplied by 10^(−dB/20). Bins judged to be signal keep a gain of 1.
  - 6 dB gives a gain of 0.50.
  - 12 dB gives 0.25.
  - 24 dB gives 0.063.
  - 48 dB gives 0.004.
- So the dB value is a floor for the noise bins. It does not subtract a fixed amount from the whole signal.
- These gains are then smoothed over time (attack and release) and across frequency. The frequency smoothing averages the gains of neighbouring bins geometrically.
- Classification [SRC, INF]: a bin counts as noise when the second-highest of its powers over the last few analysis windows is at most (Sensitivity × ln 10) × the profile's mean power for that band. A larger Sensitivity therefore labels more of the audio as noise.

**Artifacts and advice from the manual** [M]
- Artifacts sound like random bursts of very short tones at random frequencies. The manual calls them "musical noise", "bird song" or "tinkly-bells", and says they may be visible in Spectrogram view.
  - They appear when the real noise floor is higher than the profile suggests: Sensitivity is too low, or the profile does not represent the whole track.
  - The newer audacityteam.org manual (probably Audacity 4) warns that overdoing it gives "metallic, watery artefacts" and recommends a modest reduction that leaves some noise behind.
- Use the **lowest** Noise reduction value that gets the noise to an acceptable level. Use the **lowest** Sensitivity that removes the noise without artifacts.
  - Lower Sensitivity keeps more of the wanted sound, but can increase the tinkly artifacts.
- Use **Residue** with Preview to judge the damage. If you can recognise pieces of the wanted sound in the residue, the settings are too high.
- Frequency smoothing of 1–6 bands can make artifacts more acceptable, but can dull the wanted audio. Lower values tend to suit music and higher values spoken word. With strong, wideband signal and light noise the manual suggests 0.
- The manual says some distortion is normal. It gets worse when the noise is loud or variable, or when the signal is not much louder than the noise.
- **Profile:** a longer profile is better. Duplicating a short noise sample to make it longer does not help. For several kinds of noise, profile and reduce one at a time. The profile's sample rate must match the track's.
- **Order of steps:** run Notch Filter and Click Removal **before** Noise Reduction. Amplify/Normalize can go before or after. Compression and other effects go after.
- **Noise Gate:** the support site suggests running a Noise Gate after Noise Reduction, so that the Noise Reduction settings can be less aggressive [SUP].
- **Known issues:** an existing envelope on the clip is removed (GitHub issue 5099). Applying to part of a time-stretched clip splits the clip [M].
- **Several light passes:** neither the manual nor the support site recommends this. See "Not found / unclear".

**Macros and scripting** (details in §7b): the command id is `NoiseReduction:` with **no parameters**. The Scripting Reference says it is "not currently available from scripting" [M].

Sources:
- https://manual.audacityteam.org/man/noise_reduction.html
- https://support.audacityteam.org/au3/repairing-audio/noise-reduction-removal
- https://www.audacityteam.org/manual/effects/noise-removal-and-repair/noise-reduction (newer manual, probably Audacity 4; ranges agree with the 3.7.9 code)
- https://manual.audacityteam.org/man/alternative_noise_reduction_techniques.html
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/src/effects/NoiseReduction.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/NoiseReductionBase.cpp

---

## 2. High-Pass Filter, Low-Pass Filter, and Filter Curve EQ as an alternative

**Menu:** Effect > EQ and Filters > High-Pass Filter (or Low-Pass Filter) [M]. Both are Nyquist effects (`highpass.ny`, `lowpass.ny`) [NY].

| Control (dialog label) | Macro key | Unit | Range | Default | Notes |
|---|---|---|---|---|---|
| **Frequency (Hz)** | `FREQUENCY` | Hz | at least 0.1 Hz and below half the track's sample rate (checked when the effect runs; otherwise an error) [NY] | 1000 [NY] | The −3 dB cutoff. Beyond it the sound is reduced progressively, not removed. There is a little attenuation on the pass side too [M]. |
| **Roll-off (dB per octave)** | `ROLLOFF` | dB/octave | choices "6 dB", "12 dB", "24 dB", "36 dB", "48 dB" (macro values `dB6`, `dB12`, `dB24`, `dB36`, `dB48`) [NY] | 6 dB [NY] | How steep the slope is. 6 dB means a 6 dB drop per octave beyond the cutoff [M]. |

Implementation [NY]:
- High-pass uses Nyquist `hp`, `highpass2`, `highpass4`, `highpass6` or `highpass8` for 6, 12, 24, 36 or 48 dB.
- Low-pass uses the matching `lp` / `lowpass2…8`.

Advice and pitfalls [M]:
- For more attenuation, run the effect again or choose a steeper roll-off.
- The same time-stretch and envelope (issue 5099) caveats as in §1 apply.

**Filter Curve EQ as an alternative** [M][SRC]
- **Menu:** Effect > EQ and Filters > Filter Curve EQ. The slider-based version is Effect > Graphic EQ.
- **How you draw the curve:**
  - Click on the graph to add control points (at most 200). Drag a point off the graph to delete it.
  - The blue line is what you drew. The green line is what is actually applied; it is forced smoother where the gain changes sharply over a small frequency range.
- **Controls:**
  - Linear Frequency Scale (off by default, so the scale is logarithmic).
  - Vertical scale sliders (default +30 to −30 dB).
  - Flatten, Invert, Show grid lines.
  - Select Curve and Save/Manage Curves. The manual says imports now expect .TXT files; an XML-to-TXT converter exists for older curves.
- **Length of Filter** (the FIR length) is **not shown** in Filter Curve EQ in 3.7.9; it appears only in the legacy Equalization dialog [SRC]. The default length is 8191 taps (range 21–8191) [SRC].
- **No automatic clipping protection.** If the curve boosts anything, normalize to −3 dB or lower first [M].
- **All tracks need the same sample rate** [M].
- **Factory presets (Filter Curve EQ)** [SRC] include "100Hz Rumble", "Bass Cut" (−50 dB at 150 Hz rising to 0 dB at 300 Hz), "Low rolloff for speech" (−120 dB at 50 Hz up to 0 dB at 100 Hz), "Telephone", "Treble Cut" and others.
- **High-pass with Filter Curve EQ** [INF]: put points at strongly negative dB below the cutoff and at 0 dB above it. The FIR curve can be much steeper than 48 dB/octave, at the cost of the green-curve smoothing.

Sources:
- https://manual.audacityteam.org/man/high_pass_filter.html
- https://manual.audacityteam.org/man/low_pass_filter.html
- https://manual.audacityteam.org/man/filter_curve_eq.html
- `/Applications/Audacity.app/Contents/plug-ins/highpass.ny` and `lowpass.ny` (installed 3.7.9)
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/EqualizationParameters.h
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/EqualizationBase.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/src/effects/EqualizationUI.cpp

---

## 3. Notch Filter, and narrow band-stops

**Menu:** Effect > EQ and Filters > Notch Filter [M]. It is a Nyquist effect (`notch.ny`, using `notch2`) [NY].

| Control (dialog label) | Macro key | Unit | Range | Default | What it does |
|---|---|---|---|---|---|
| **Frequency (Hz)** | `FREQUENCY` | Hz | at least 0.1 Hz and below half the track's sample rate [NY] | 60 [NY][M] | Centre of the notch. |
| **Q (higher value reduces width)** | `Q` | none | 0.1–1000 [NY] | 1 [NY][M] | Width of the notch. Q > 1 is narrower, Q < 1 wider [M]. As a standard second-order filter, bandwidth ≈ centre frequency / Q; the Spectral Edit Multi Tool sets q = fc/(f_high − f_low) [NY][INF]. |

Advice from the manual [M]:
- Mains hum is 50 Hz in Europe and 60 Hz in North America. Notch the fundamental first.
- Then use Analyze > Plot Spectrum (larger Size, "Log" axis) to find harmonics and notch each one.
  - Read the exact peak frequency with the crosshair. The values are approximate because of windowing.
- Use a higher Q on higher harmonics to reduce artifacts; the manual suggests Q 2–10 for hum.
- A notch can be too deep and damage the wanted sound; a higher Q may then be better.
- Mild Noise Reduction can clean up what is left.
- The support site adds that a higher Q affects fewer frequencies, and gives the 50/100/150 Hz harmonic example [SUP].

**Narrow band-stop alternatives**
- **Filter Curve EQ** [M][INF]:
  - Put four points: 0 dB just below the band, two points at −X dB across the band, and 0 dB just above it.
  - The macro form is `FilterCurve:f0=… v0=0 f1=… v1=-30 f2=… v2=-30 f3=… v3=0 FilterLength="8191" InterpolateLin="0" InterpolationMethod="B-spline"`. This is the same format Audacity itself saves in `pluginsettings.cfg` [LOC].
  - Very narrow, deep notches are limited by the 8191-tap FIR and by the smoothing of the green curve [M][INF].
- **Spectral Delete** (time-limited band-stop) and **Spectral Edit Multi Tool** (notch whose width comes from the selection). See §5.

Sources:
- https://manual.audacityteam.org/man/notch_filter.html
- https://support.audacityteam.org/au3/repairing-audio/noise-reduction-removal
- `/Applications/Audacity.app/Contents/plug-ins/notch.ny`
- https://manual.audacityteam.org/man/filter_curve_eq.html
- https://manual.audacityteam.org/man/spectral_selection.html

---

## 4. Click Removal, Repair, Clip Fix

### Click Removal

**Menu:** Effect > Noise Removal and Repair > Click Removal [M]. It is a built-in C++ effect.

| Control (dialog label, 3.7.9) | Macro key | Unit | Range | Default | What it does |
|---|---|---|---|---|---|
| **Threshold (lower is more sensitive):** | `Threshold` | none | 0–900 | 200 | Detection threshold. Lower values catch softer clicks but risk false detections that damage the audio. Higher values may miss clicks [M]. |
| **Max Spike Width (higher is more sensitive):** | `Width` | samples [INF from algorithm] | 0–40 | 20 | Longest spike treated as a click. Too high gives false detections; too low leaves clicks [M]. |

Labels, ranges and defaults are from [SRC] `ClickRemovalBase.h` and `src/effects/ClickRemoval.cpp`. In the algorithm, a spike is flagged when its short-window power exceeds Threshold/10 × the local average power [SRC, INF].

- The selection must be longer than 4096 samples (about 93 ms at 44.1 kHz). Otherwise you get "Selection must be larger than 4096 samples" [M][SRC].
- "Algorithm not effective on this audio. Nothing changed." means nothing was detected. Try a larger selection, a lower Threshold or a larger Max Spike Width [M].
- It is designed for vinyl clicks. Clicks of 10 ms or longer may not be removed. Rapid soft crackle responds better to Noise Reduction [M][SUP].
- The support site says the defaults "should work in most cases" and suggests previewing first [SUP].

### Repair

**Menu:** Effect > Noise Removal and Repair > Repair. It has no parameters [M][SRC].
- It replaces at most **128 samples** with audio interpolated from either side. Longer selections give an error [M][SRC].
- It needs real audio on at least one side of the selection. It cannot be used on time-stretched clips [M].
- **Workflow** [M]:
  - Zoom in until you can see samples.
  - Set the Selection toolbar to hh:mm:ss + samples, so you can keep the selection within 128 samples.
  - Listen to the result. If it is poor, undo and try a wider or narrower selection.
- To repair one channel of a stereo track, split it to mono, repair, then rejoin [M].
- As a last resort for a click, Silence (Cmd+L) is preferable to a loud click [SUP].

### Clip Fix

**Menu:** Effect > Noise Removal and Repair > Clip Fix [M]. It is a Nyquist effect (`clipfix.ny`).

| Control (dialog label) | Macro key | Unit | Range | Default | What it does |
|---|---|---|---|---|---|
| **Threshold of Clipping (%)** | `THRESHOLD` | % of the selection's peak | 0–100 | 95 [NY] | Samples at or above this fraction of the peak are treated as clipped [M][NY]. |
| **Reduce amplitude to allow for restored peaks (dB)** | `GAIN` | dB | −30 to 0 | −9 [NY][M] | Lowers the whole selection to make room for the rebuilt peaks [M]. |

- It rebuilds clipped regions by cubic interpolation from the slopes on either side [NY]. It only works well on **lightly** clipped audio [M].
- It is slow; process a few seconds at a time [M].
- It assumes the positive and negative peaks are clipped at the same level. If only one side is restored, remove DC offset first (Normalize with "Remove DC offset") [M].
- The envelope and time-stretch caveats from §1 apply [M].

Sources:
- https://manual.audacityteam.org/man/click_removal.html
- https://manual.audacityteam.org/man/repair.html
- https://manual.audacityteam.org/man/clip_fix.html
- https://support.audacityteam.org/au3/repairing-audio/removing-clicks-pops
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/ClickRemovalBase.h
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/Repair.cpp
- `/Applications/Audacity.app/Contents/plug-ins/clipfix.ny`

---

## 5. Spectral editing

**Spectrogram view** [M]
- Open the track's dropdown menu (click the track name) and choose **Spectrogram**, or **Multi-view** for waveform and spectrogram together.
- Right-click the vertical ruler to change the scale (Linear, Logarithmic, Mel, Bark, ERB, Period).
- Window size trades frequency detail against time detail. Larger windows give better low-frequency resolution and worse time resolution. Use a small window to find clicks and a large one to pin down a tone.

**Global defaults** (Preferences > Spectrograms) [M][SRC]:
- Scale Mel; Algorithm Frequencies; Window size 2048; Window type Hann.
- Min frequency 0, Max frequency 20000.
- Gain 20 dB, Range 80 dB, High boost 0 dB/decade.
- **Enable Spectral Selection** = on (`/Spectrum/EnableSpectralSelection` default true).
- Each track can override these in its own Spectrogram Settings.


**Spectral selection** [M]
- It needs Spectrogram view **and** "Enable Spectral Selection" turned on (in Preferences or the track's Spectrogram Settings).
- Drag horizontally for the time range and vertically for the frequency range.
- The centre frequency is the geometric mean of the two bounds.
- Drag the centre line to snap it to peaks (hold Shift to move it smoothly). Shift-drag a boundary to keep the opposite boundary fixed. Q toggles the spectral selection off and on.
- If only one bound is defined, the selection runs to the edge of the spectrum.
- The Spectral Selection toolbar lets you type exact values.
- Only the "spectral" effects listed below use the frequency range. Other effects, and Cut/Delete, ignore it.
- The upper limit follows the project sample rate, not the track's.
- The manual calls spectral editing best for a steady tone with few harmonics, such as mains hum, and poor for broadband noise like traffic.
- **Errors:** if the track is not in spectrogram view, or no bound is defined, the effect stops with an error [M][SRC]. For Nyquist spectral effects the dialog appears **before** that error [M].

All four spectral effects are under **Effect > Spectral Tools**. Every one crossfades into and out of the processed region over 10 ms at each end of the time selection [NY].

| Effect | Macro id / keys | Parameters | What it does |
|---|---|---|---|
| **Spectral Delete** | `SpectralDelete:` (id from the CamelCase naming rule; **not listed** in the Scripting Reference; check with `GetInfo`) | none, no dialog [M][NY] | Removes the selected band for the selected time [M]. Implementation [NY]: windowed-sinc low-pass + high-pass (band-stop) with a transition width of 1 % of each edge frequency. A lower bound below 0.002 × sample rate (about 88 Hz at 44.1 kHz, 96 Hz at 48 kHz) is ignored, so everything below the upper bound is removed; the manual says the same for about 100 Hz. Very narrow selections are widened to ±1 % around the centre. |
| **Spectral Edit Multi Tool** | `SpectralEditMultiTool:` | none [M][R] | Both bounds defined: a notch centred on the selection's centre, with Q = centre/(high − low) [NY]. Only an upper bound: high-pass at 12 dB/oct. Only a lower bound: low-pass at 12 dB/oct [M][NY]. A lower bound of 0 Hz does **not** apply the filter [M]. Repeat with Cmd+R for more depth [M]. |
| **Spectral Edit Parametric EQ** | `SpectralEditParametricEq:` key `CONTROL-GAIN` | **Gain (dB)**, −24 to +24, default 0; 0 does nothing [NY] | Peaking (bell) boost or cut at the selection's centre frequency, with width from the selection [M][NY]. Both bounds are required and the lower one must be above 0 Hz [M]. |
| **Spectral Edit Shelves** | `SpectralEditShelves:` key `CONTROL-GAIN` | **Gain (dB)**, −24 to +24, default 0 [NY] | Only an upper bound (or a lower bound of 0): low shelf. Only a lower bound: high shelf. Both bounds: gain applied between the two shelves. A shelf is not a high-/low-pass and does not remove frequencies [M][NY]. |

**Scripting caveats** [SRC, INF]:
- `SelectFrequencies` always sets **both** bounds; a missing `Low` becomes 0 Hz. So from a script, the "one-sided" modes of the Multi Tool are not reachable. Use High-passFilter/Low-passFilter instead.
- Spectral Delete with Low=0 does act as "remove everything below High" (see the table).
- Before running spectral effects from a script, set the track view: `SetTrack: Display="Spectrogram" SpectralSel=1`. This also works with `SetTrackVisuals`. Multi-view also counts as spectrogram view.

Sources:
- https://manual.audacityteam.org/man/spectrogram_view.html
- https://manual.audacityteam.org/man/spectrograms_preferences.html
- https://manual.audacityteam.org/man/spectral_selection.html
- https://manual.audacityteam.org/man/spectral_delete.html
- https://manual.audacityteam.org/man/spectral_edit_multi_tool.html
- https://manual.audacityteam.org/man/spectral_edit_parametric_eq.html
- https://manual.audacityteam.org/man/spectral_edit_shelves.html
- `/Applications/Audacity.app/Contents/plug-ins/spectral-delete.ny`, `SpectralEditMulti.ny`, `SpectralEditParametricEQ.ny`, `SpectralEditShelves.ny`
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-nyquist-effects/NyquistBase.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-wave-track-settings/SpectrogramSettings.cpp

---

## 6. Normalize, Amplify, Loudness Normalization

All three are under **Effect > Volume and Compression** [M].

### Normalize

Dialog labels are from the 3.7.9 code; the manual words one of them differently ("Normalize Maximum Amplitude to").

| Dialog label | Macro key | Unit | Range | Default |
|---|---|---|---|---|
| **Remove DC offset (center on 0.0 vertically)** | `RemoveDcOffset` | 0/1 | – | 1 |
| **Normalize peak amplitude to** [value] dB (checkbox + value) | `ApplyVolume` (checkbox) / `PeakLevel` (value) | dB(FS) | −145 to 0 | on / −1.0 |
| **Normalize stereo channels independently** | `StereoIndependent` | 0/1 | – | 0 |

- **Version mismatch:** the online Scripting Reference names the checkbox key `ApplyGain`. The 3.7.9 code and the installed `lib-builtin-effects.dylib` use **`ApplyVolume`**, and no `ApplyGain` string exists in the binary [SRC][LOC]. Missing keys silently fall back to the default [SRC, INF], so `ApplyGain=0` would be ignored.
- **What it does** [M]:
  - Sets the selection's peak to the target level and can remove DC offset.
  - With several tracks selected, **each** track is normalized to the same peak, so their relative levels are not kept.
  - Positive targets are not allowed (use Amplify for that).
- **Workflow** [M]: right after import, use Normalize only to remove DC offset. Set the final peak level as the last step before export. −1 dB leaves headroom.

### Amplify

| Dialog label | Macro key | Unit | Range | Default |
|---|---|---|---|---|
| **Amplification (dB):** | not saved as dB; stored as `Ratio` | dB in the dialog; **linear factor** in the macro | Ratio 0.003162–316.23 (±50 dB) | Dialog opens at the gain that brings the peak to 0 dB [M]. Ratio factory default 0.9 [SRC][LOC] |
| **New Peak Amplitude (dB):** | – (derived) | dB | – | – |
| **Allow clipping** | `AllowClipping` | 0/1 | – | 0 (unchecked) [SRC][LOC] |

- One gain is applied to every selected track, so their balance is kept (unlike Normalize) [M].
- If clipping is not allowed and the result would exceed 0 dB, OK is disabled [M].
- In macros, `Ratio` is linear amplitude: Ratio = 10^(dB/20), so +6 dB ≈ `Ratio="1.995"` [SRC].

### Loudness Normalization

| Dialog label | Macro key | Unit | Range | Default |
|---|---|---|---|---|
| **Normalize** [perceived loudness / RMS] **to** [value] LUFS or dB | `NormalizeTo` (0 = perceived loudness, 1 = RMS), `LUFSLevel`, `RMSLevel` | LUFS / dB | −145 to 0 | 0 (perceived loudness), −23 LUFS, −20 dB |
| **Normalize stereo channels independently** | `StereoIndependent` | 0/1 | – | 0 |
| **Treat mono as dual-mono (recommended)** | `DualMono` | 0/1 | – | 1 |

- −23 LUFS is the EBU R128 level, and the result is quiet [M].
- It does not protect peaks; check for clipping yourself [M][INF].
- Use it as the last step before export [M].

Sources:
- https://manual.audacityteam.org/man/normalize.html
- https://manual.audacityteam.org/man/amplify.html
- https://manual.audacityteam.org/man/loudness_normalization.html
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/NormalizeBase.h
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/AmplifyBase.h
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-builtin-effects/LoudnessBase.h
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/src/effects/Normalize.cpp

---

## 7. Automation

### 7a. Macros

- **What they are:** a fixed sequence of commands with no branching. Build and test them in **Tools > Macro Manager**. Apply them with Tools > Apply Macro (to the Project or to Files). Do not process more than 500 files at a time [M][SUP].
- **Where they are stored on macOS:** `~/Library/Application Support/audacity/Macros/<Name>.txt`, one file per macro [M].
- **Output of "Apply to Files":** if Macro output is blank, files go to `~/Documents/macro-output` [M].

**File syntax** (from `MacroCommands::ReadMacro` / `WriteMacro`) [SRC]:
- One command per line: `CommandId:key="value" key2="value"`.
  - Audacity writes no space after the colon. Parameters are `key="value"` pairs separated by spaces.
  - Lines with no `:` are skipped. There is no comment syntax.
- Booleans are written 1/0 [M].
- Keys are case-insensitive (wxFileConfig default), and command ids are case-insensitive (`CommandID` is a case-insensitive identifier) [SRC]. Audacity itself writes Nyquist keys in upper case (`FREQUENCY`) [LOC].
- Use double quotes; the parameter string is split DOS-style [SRC, INF].
- Either "." or "," is accepted as the decimal separator [SRC].
- **Using a preset:** `Effect:Use_Preset="User Preset:<name>"`, `"Factory Preset:<name>"` or `"<Factory Defaults>"` loads that preset instead of individual keys [SRC]. The support examples include `Repair:Use_Preset="<Factory Defaults>"` [SUP].

**How parameters behave** [SRC, INF]:
- Built-in C++ effects (Normalize, Amplify, Click Removal, Loudness, Filter Curve):
  - A **missing** key takes the **factory default**, not the last-used value.
  - An **out-of-range** value makes the command fail.
- Nyquist effects (filters, Notch, Clip Fix, spectral effects), when run from a macro or script:
  - Missing or out-of-range keys are **silently ignored** and the current value is kept.
- **Always give every parameter explicitly** [M].

**Selection:**
- For "Apply to Files" there is no selection to begin with, so the macro must make one [SUP].
- If nothing is selected, effects select everything if the "select all audio" preference allows it [SRC].

Example macro, saved as `~/Library/Application Support/audacity/Macros/BirdClean.txt` (ids and keys checked against 3.7.9):

```
SelectAll:
High-passFilter:FREQUENCY="250" ROLLOFF="dB24"
NotchFilter:FREQUENCY="50" Q="10"
ClickRemoval:Threshold="200" Width="20"
Normalize:ApplyVolume="1" PeakLevel="-1" RemoveDcOffset="1" StereoIndependent="0"
```

**Which effects take parameters in macros:** see the table in "Macro/script command ids" below. Noise Reduction, Repair, Spectral Delete and Spectral Edit Multi Tool take none.

### 7b. Noise Reduction in macros and scripts (verified: no parameters, no way to choose the profile)

- **No parameters.** `NoiseReduction:` has no automation parameters [M][SRC]. Its dB, Sensitivity and Smoothing values are the last values set in the dialog, read from `[Effects/NoiseReduction]` in audacity.cfg [SRC].
- **Profile behaviour** [M][SUP][F][SRC]:
  - If a profile already exists in this session, it is used.
  - If not, the run **captures a profile from the current selection instead of reducing**. In the source, the first run in a session profiles; after a successful profile, later runs reduce.
  - With "Apply to Files", the whole of the first file becomes the profile. The manual suggests naming a noise-only file so it sorts first.
- **No reset.** A macro or script cannot load, clear or replace a profile. It is dropped only by clicking Get Noise Profile in the GUI or by quitting Audacity [F: Steve, May 2025][SRC]. There is no way to save a profile to a file [F].
- **What this means for a script** [INF, not tested]:
  - Once per Audacity session: select a noise-only region and run `NoiseReduction:` (this captures the profile; the audio is unchanged). Then select the target and run `NoiseReduction:` again to reduce.
  - A **new profile** needs either a restart of Audacity or the user clicking Get Noise Profile.
  - Changing the dB/Sensitivity/Smoothing values from a script (`SetPreference: Name="Effects/NoiseReduction/Gain" Value="12"`) is **unverified**. The effect reads these preferences once, when it is created [SRC], so it may need a restart.
- The forum view is to run Noise Reduction by hand, or capture the profile by hand before running the macro [F].

### 7c. mod-script-pipe (scripting over named pipes)

**Enabling it** [M]:
1. Open Audacity > Preferences (Cmd+,) > **Modules**.
2. Set `mod-script-pipe` to **Enabled** (the page notes that changes only take effect after a restart).
3. Restart Audacity and check that it still says Enabled.

**Security** [M]: other software can use the pipe to control Audacity. Avoid it on multi-user systems or on a web server.

**Pipe names on macOS/Linux** [SRC: `PipeServer.cpp`]:
- `/tmp/audacity_script_pipe.to.<uid>` — the script writes commands here.
- `/tmp/audacity_script_pipe.from.<uid>` — the script reads replies here.
- `<uid>` is the numeric user id from `getuid()` (`id -u`; often 501 on a single-user Mac).
- They are created when the module loads. They are not always removed at quit, so their existence does not prove Audacity is running [M].

**Protocol** [SRC: `pipe_test.py`, `Command.cpp`]:
1. Open the **to** pipe for writing **first**, then the **from** pipe for reading. Audacity opens them in that order and blocks otherwise.
2. Write one command per line, ending in `\n`.
3. Read lines until an empty line. The reply text ends with `BatchCommand finished: OK` or `BatchCommand finished: Failed!`.
4. Only one project at a time is supported. There is no reliable way to abort a command. Some commands need the project window to have focus [M].
5. An error dialog blocks automation until someone closes it [pyaudacity README].

**Official clients:**
- `scripts/piped-work/pipe_test.py` (minimal test).
- `scripts/piped-work/pipeclient.py` (threaded, with timeout).

**Third-party client:** `pyaudacity` (PyPI, by Al Sweigart). It is a pure-Python wrapper with `pyaudacity.do("Cmd: …")`. Its README calls it "semi-complete", says Audacity must be running, and says commands go to the last window opened.

**Commands for a typical job** (parameter names from the 3.7.9 code [SRC]):
- `Import2: Filename="/abs/path/in.wav"`
  - Imports into the current project. If the project was empty, everything is then selected.
- `Select: Start=1.5 End=3.0 Track=0 TrackCount=1 Mode=Set`
  - Times are in seconds. Tracks are numbered from 0. `RelativeTo` is one of ProjectStart / Project / ProjectEnd / SelectionStart / Selection / SelectionEnd.
  - `Select` also accepts `High`/`Low`.
  - **Pitfall** [SRC, INF]: `Select` always applies its track part, so if you leave out Track/TrackCount it selects **only track 0**. Use `SelectTime:` to change only the time range.
- `SelectTime: Start=… End=… RelativeTo=…`
- `SelectFrequencies: High=8000 Low=6000` (Hz; a missing bound becomes 0)
- `SelectTracks: Track=0 TrackCount=1 Mode=Set|Add|Remove`
- **Running an effect on a selection:** set the time (and, for spectral effects, frequency) selection, then send the effect command with all its keys. For example:
  - `High-passFilter: FREQUENCY=300 ROLLOFF=dB24`
  - `SetTrack: Display=Spectrogram SpectralSel=1`, then `SelectFrequencies: Low=6000 High=8000`, then `SpectralDelete:`
- `Export2: Filename="/abs/path/out.wav" NumChannels=1`
  - The format comes from the file extension, which is required.
  - It exports the **selected tracks** over the **current time selection**, mixed to NumChannels (default **1 = mono**) at the project rate.
  - Bit depth and other format options are the last ones used in File > Export (they cannot be set here) [SRC][SUP].
- **Discovery commands:**
  - `GetInfo: Type=Commands Format=JSON` lists every command with its live parameter names on the installed build. Use it to settle any doubt in this document.
  - `Help: Command="High-passFilter"` gives one command's parameters.

Minimal Python, written from `pipe_test.py`:

```python
import os
uid = os.getuid()
TO, FROM = f"/tmp/audacity_script_pipe.to.{uid}", f"/tmp/audacity_script_pipe.from.{uid}"
tofile = open(TO, "w"); fromfile = open(FROM, "r")   # order matters
def do(cmd):
    tofile.write(cmd + "\n"); tofile.flush()
    out = []
    while True:
        line = fromfile.readline()
        if line == "\n" and out: break
        out.append(line)
    return "".join(out)          # ends with "BatchCommand finished: OK" or "...Failed!"
```

### Checking whether mod-script-pipe is enabled

Look in `~/Library/Application Support/audacity/audacity.cfg`, section `[Module]`: `mod-script-pipe=1` means enabled. A fresh install has `=4` (on 2026-12-08 this was the case on the author's Mac, while the other bundled modules were `=1`).

- 4 means "New" (shown as "No choice made" in Preferences > Modules). In 3.7.9 a module in this state is **not loaded**. `ModuleManager.cpp` skips New modules unless they are on a built-in auto-enable list, and mod-script-pipe is not on that list.
- With the module not loaded, no `/tmp/audacity_script_pipe.*` exists even while Audacity runs.

Module status values (enum in `libraries/lib-module-manager/ModuleSettings.h`, 3.7.9) [SRC]:

| Value | Name in code | Label in Preferences > Modules | Meaning |
|---|---|---|---|
| 0 | kModuleDisabled | Disabled | Not loaded. |
| 1 | kModuleEnabled | Enabled | Loaded at startup. |
| 2 | kModuleAsk | Always ask | Audacity asks at every start whether to load it. |
| 3 | kModuleFailed | Failed | Audacity considers it bad. Status is set to 3 just before each load attempt, so a crash during loading leaves it at Failed. |
| 4 | kModuleNew | No choice made | Found but never decided. Not loaded unless auto-enabled. |

- **Reset after updates:** Audacity resets the status to 4 whenever the module file's modification time differs from the `[ModuleDateTime]` entry, for example after an Audacity update [SRC]. Expect to re-enable it after each update.
- **Editing the file instead** [INF]: setting `mod-script-pipe=1` in audacity.cfg while Audacity is **quit** should have the same effect as the Preferences switch. This is a config change, so ask the user first.

Sources:
- https://manual.audacityteam.org/man/macros.html
- https://manual.audacityteam.org/man/scripting.html
- https://manual.audacityteam.org/man/scripting_reference.html
- https://manual.audacityteam.org/man/modules_preferences.html
- https://support.audacityteam.org/audio-editing/macros/manage-macros
- https://support.audacityteam.org/au3/audio-editing/macros/macros-examples
- https://forum.audacityteam.org/t/clear-reset-noise-profile/139183
- https://forum.audacityteam.org/t/noise-reduction-in-macros/110018
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/modules/scripting/mod-script-pipe/PipeServer.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/scripts/piped-work/pipe_test.py
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/scripts/piped-work/pipeclient.py
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-module-manager/ModuleSettings.h
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/libraries/lib-module-manager/ModuleManager.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/src/BatchCommands.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/src/commands/SelectCommand.cpp
- https://github.com/audacity/audacity/blob/Audacity-3.7.9/src/commands/ImportExportCommands.cpp
- https://github.com/asweigart/pyaudacity and https://pypi.org/project/pyaudacity

---

## Macro/script command ids (checked against 3.7.9)

How each row was checked:

- **R** = listed in the online Scripting Reference.
- **S** = 3.7.9 source or bundled .ny file.
- **L** = Audacity wrote these exact keys into the local `pluginsettings.cfg`.
- **D** = id derived from the source naming rule: the effect name is split on spaces, each word gets a capital first letter and the rest lower-case, and the words are joined. Not in the Reference; confirm with `GetInfo`.

| Command id | Parameters (key: type, range, default) | Example line | Check |
|---|---|---|---|
| `NoiseReduction:` | none (uses the dialog's last settings and the in-session profile) | `NoiseReduction:` | R, S |
| `High-passFilter:` | `FREQUENCY`: Hz, ≥0.1 and < Nyquist, 1000. `ROLLOFF`: dB6\|dB12\|dB24\|dB36\|dB48, dB6 | `High-passFilter:FREQUENCY="250" ROLLOFF="dB24"` | R (lower-case, defaults shown as 0), S, L |
| `Low-passFilter:` | same as High-pass | `Low-passFilter:FREQUENCY="12000" ROLLOFF="dB12"` | R, S, L |
| `NotchFilter:` | `FREQUENCY`: Hz, 60. `Q`: 0.1–1000, 1 | `NotchFilter:FREQUENCY="50" Q="10"` | R, S |
| `FilterCurve:` | `FilterLength`: 21–8191, 8191. `InterpolateLin`: 0/1, 0. `InterpolationMethod`: B-spline\|Cosine\|Cubic, B-spline. `f0`…`f199`: Hz > 0. `v0`…`v199`: dB. Or `Use_Preset="User Preset:<name>"` | `FilterCurve:f0="5500" v0="0" f1="5900" v1="-30" f2="6100" v2="-30" f3="6500" v3="0" FilterLength="8191" InterpolateLin="0" InterpolationMethod="B-spline"` | R, S, L |
| `GraphicEq:` | same keys as FilterCurve | – | R, S |
| `ClickRemoval:` | `Threshold`: 0–900, 200. `Width`: 0–40, 20 | `ClickRemoval:Threshold="200" Width="20"` | R, S |
| `Repair:` | none (≤128-sample selection) | `Repair:` | R, S |
| `ClipFix:` | `THRESHOLD`: %, 0–100, 95. `GAIN`: dB, −30–0, −9 | `ClipFix:THRESHOLD="95" GAIN="-9"` | R (defaults shown as 0), S |
| `SpectralDelete:` | none | `SpectralDelete:` | D, S |
| `SpectralEditMultiTool:` | none | `SpectralEditMultiTool:` | R, S |
| `SpectralEditParametricEq:` | `CONTROL-GAIN`: dB, −24–24, 0 | `SpectralEditParametricEq:CONTROL-GAIN="-20"` | R, S |
| `SpectralEditShelves:` | `CONTROL-GAIN`: dB, −24–24, 0 | `SpectralEditShelves:CONTROL-GAIN="-12"` | R, S |
| `Normalize:` | `PeakLevel`: dB, −145–0, −1. **`ApplyVolume`**: 0/1, 1 (Reference says `ApplyGain` — outdated). `RemoveDcOffset`: 0/1, 1. `StereoIndependent`: 0/1, 0 | `Normalize:ApplyVolume="1" PeakLevel="-1" RemoveDcOffset="1" StereoIndependent="0"` | R (partly), S, binary |
| `Amplify:` | `Ratio`: linear 0.003162–316.23, 0.9. `AllowClipping`: 0/1, 0 | `Amplify:Ratio="1.995" AllowClipping="0"` | R, S, L |
| `LoudnessNormalization:` | `NormalizeTo`: 0 = LUFS / 1 = RMS, 0. `LUFSLevel`: −145–0, −23. `RMSLevel`: −145–0, −20. `StereoIndependent`: 0. `DualMono`: 1 | `LoudnessNormalization:NormalizeTo="0" LUFSLevel="-23" StereoIndependent="0" DualMono="1"` | R, S |
| `Import2:` | `Filename`: string | `Import2:Filename="/Users/me/rec/in.wav"` | R, S |
| `Export2:` | `Filename`: string, needs an extension (default `<export dir>/exported.wav`). `NumChannels`: int, 1 | `Export2:Filename="/Users/me/rec/out.wav" NumChannels="1"` | R, S |
| `Select:` | `Start`, `End`: s. `RelativeTo`: enum. `High`, `Low`: Hz. `Track`, `TrackCount`. `Mode`: Set\|Add\|Remove | `Select:Start="0" End="2" Track="0" TrackCount="1" Mode="Set"` | R, S |
| `SelectTime:` | `Start`, `End`, `RelativeTo` | `SelectTime:Start="0" End="2" RelativeTo="ProjectStart"` | R, S |
| `SelectFrequencies:` | `High`, `Low`: Hz ≥ 0 | `SelectFrequencies:High="8000" Low="6000"` | R, S |
| `SelectTracks:` | `Track`: from 0. `TrackCount`. `Mode`: Set\|Add\|Remove | `SelectTracks:Track="0" TrackCount="1" Mode="Set"` | R, S |
| `SelectAll:` / `SelectNone:` | none | `SelectAll:` | R |
| `SetTrack:` (or `SetTrackVisuals:`) | among others `Display`: Waveform\|Spectrogram\|Multi-view. `SpectralSel`: 0/1. `Volume` (3.7.9; the Reference says `Gain`) | `SetTrack:Display="Spectrogram" SpectralSel="1"` | R, S |
| `GetInfo:` | `Type`: Commands\|Menus\|Preferences\|Tracks\|Clips\|Envelopes\|Labels\|Boxes. `Format`: JSON\|LISP\|Brief | `GetInfo:Type="Commands" Format="JSON"` | R, S |
| `Help:` | `Command`, `Format` | `Help:Command="NotchFilter"` | R |
| `SetPreference:` | `Name`, `Value`, `Reload`: 0/1 | `SetPreference:Name="Effects/NoiseReduction/Gain" Value="12"` (effect unverified) | R |
| `SaveProject2:` / `OpenProject2:` | `Filename`, `AddToHistory` (Save also takes `Compress`) | `SaveProject2:Filename="/Users/me/rec/x.aup3"` | R |
| `RemoveTracks:` | none | `RemoveTracks:` | R |

---

## Not found / unclear

1. **Several light Noise Reduction passes.** No official page (manual, support, newer manual) recommends this over one stronger pass. The forum search found no team statement either. Treat it as folklore unless you test it.
2. **"Watery" wording.** It appears only in the newer audacityteam.org manual (which looks like Audacity 4 documentation). The 3.x manual says "musical noise / bird song / tinkly-bells".
3. **Setting Noise Reduction values from a script.** `SetPreference` on `Effects/NoiseReduction/*` is untested. The effect probably reads them only once, when it is created.
4. **Scripted Noise Reduction runs.** "First run profiles, later runs reduce" comes from the source plus forum and manual statements about macros. It has not been run over mod-script-pipe on 3.7.9. The Scripting Reference calls the effect "not currently available from scripting".
5. **`SpectralDelete:` command id.** It is not in the online Scripting Reference. The id comes from the source naming rule; confirm it with `GetInfo: Type=Commands`.
6. **Online Scripting Reference is partly out of date** compared with 3.7.9:
   - Normalize key `ApplyGain` is now `ApplyVolume`.
   - SetTrack key `Gain` is now `Volume`.
   - Nyquist defaults are shown as 0, while the real defaults are those in this document.
   - Nyquist keys are shown in lower case, while 3.7.9 writes them in upper case; both work because keys are case-insensitive.
7. **Click Removal parameters.** The manual gives no units, ranges or defaults. "Width in samples" and the Threshold meaning (×10 power ratio) are read from the algorithm and not documented.
8. **Filter Curve EQ details.** The manual does not cover filter length, frequency resolution or pre-ringing. The 8191-tap limit is from the source; its effect on very narrow notches is my inference.
9. **Quoting in script commands.** The manual's example uses single quotes (`Text='Foo'`). The parser splits DOS-style, where only double quotes group, so double quotes (as Audacity writes them) are the safe choice. Not tested.
10. **Macro output folder.** Set in `[Directories/MacrosOut]`; if blank, Apply Macro to Files writes to `~/Documents/macro-output`.
11. **OpenVINO effects.** The third-party OpenVINO module adds an AI "Noise Suppression" effect. Not researched here; AI tools are banned for eBird/Macaulay uploads anyway (archive-rules.md).
12. **Menu label.** On macOS the source command is "Preferences" (moved to the Audacity app menu). Some docs or locales may call it Settings; this was not checked in the running app.
