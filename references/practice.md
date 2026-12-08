# Editing bird field recordings: established practice of experienced recordists

Research notes for a Claude Code skill that cleans bird recordings for archiving (Macaulay Library, xeno-canto) and for listening. Compiled 2026-12-08 from web sources.

**How to read this file**
- Each bullet ends with its source URL. Paraphrased; the few direct quotes are under 15 words.
- `[snippet]` means the page could not be fetched directly (xeno-canto, ebird.org/news and allaboutbirds.org block automated fetches with bot protection or 403; some WSRS/IASA pages now return 404). The content comes from the search engine's index of that page. Treat it as likely but unverified.
- `[synthesis]` marks my own combination of sourced points, not a recommendation found in any one source.
- `[NOT SOURCED]` marks things the brief asked for that I could not find.
- naturerecordists = the Nature Recordists mailing list (Yahoo group, 2000s–2010s), archived at cgi.cse.unsw.edu.au. Posters include Dan Dugan, Gianni Pavan, Klas Strandberg, Bernie Krause, Gordon Hempton.

---

## 0. Core principles (cross-cutting)

- Archive copy = an accurate copy of the field recording: trim and normalise; apply filters only when needed; never noise reduction or other heavy processing. https://support.ebird.org/support/solutions/articles/48001064341
- Quote, eBird/Macaulay: "Noise reduction and other extreme editing techniques should never be used" (for archive uploads). https://support.ebird.org/support/solutions/articles/48001064341
- Andrew Spencer (top xeno-canto contributor, writing on Earbirding) calls the cardinal rule to "not alter the target signal itself". https://earbirding.com/blog/archives/1768
- Former xeno-canto administrator Bob Planque: he and Willem-Pier Vellinga want recordists to avoid filtering where possible. Reasons: noise is often part of the ID problem, and birds adjust their song to background noise. [snippet] https://xeno-canto.org/forum/topic/2306
- Dan Dugan (quoted with agreement by Gianni Pavan): noise-removing algorithms damage the sound irreparably. Better to get the mic closer or use a quieter mic. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html
- WSRS newcomers' guide: overusing filtering or noise reduction can just sound odd. It describes ambitious cleaning or mastering as a black art. https://wildlife-sound.org/wildlife-recording/newcomers-guide
- Sound archives keep the original unedited. Ranft (British Library Sound Archive) describes unedited originals stored off-site, with edited copies on separate carriers. The Colombian archive BSA stores exact digital copies of the originals. https://scielo.br/j/aabc/a/LHbZZKHYBkXX6kmFmyVBTLn/?lang=en
- IASA-TC 03 (audiovisual archiving ethics, 4th ed. 2017), section 8: subjective "improvements" such as de-noising must be avoided in archival transfers. Enhancement goes only on copies (access copies), and alterations must be documented. [snippet] https://iasa-web.org/node/905 ; older v3 PDF: https://www.concernedhistorians.org/content_files/file/et/124.pdf

---

## 1. Order of operations

- **Macaulay tutorials (Audacity, Audition, Ocenaudio):** (1) keep two untouched copies of the original and edit a third; (2) trim the start; (3) trim the end; (4) normalise to −3 dB; (5) save in the original format. No filter or noise-reduction step at all. https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/ ; https://www.macaulaylibrary.org/resources/audio-editing-tutorials/prepare-sound-files-in-ocenaudio/ ; https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audition/
- **Trim before normalising.** A loud bump at the start can become the peak that normalisation keys on, leaving the bird quiet. Normalise each segment separately before joining segments. Normalising during editing also helps you hear and trim. https://support.ebird.org/support/solutions/articles/48001279641
- **Andrew Spencer, Raven Lite (2010):** crop → filter → amplify → clean up. https://earbirding.com/blog/archives/1624
- **Andrew Spencer, Audition (2010):** the steps can come in any order; he often amplifies right after cropping. Dehissing comes last and is used sparingly. https://earbirding.com/blog/archives/1768
- **Marty Michener (naturerecordists, 2004):**
  - Normalise quiet files to about 85 % first, so the noise is audible while editing.
  - Remove clicks and pops before band filtering.
  - Build one complex FFT-filter curve rather than stacking successive filters, which quickly sounds poor.
  - Save each stage under a new file name.
  - https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2004-06/msg00078.html
- **Scott Fraser (naturerecordists, 2008):** take out obvious rumble with a steep high-pass before the noise-reduction plug-in. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-09/msg00310.html
- **iZotope (audio-restoration industry):**
  - Order "deepest first": de-clip → stereo fixes → de-click/crackle → de-hum → broadband de-noise last. Reasoning: artifacts grow as they pass through later processing. https://www.izotope.com/en/learn/order-of-audio-repair-operations.html
  - A second iZotope article: tonal problems → clicks → crackles → levelling → de-noise last. https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes
- **32-bit float files that exceed 0 dBFS:** normalise them before upload. Macaulay's automatic normalisation works only on a lower-resolution copy and cannot recover that information. https://support.ebird.org/support/solutions/articles/48001279641
- **Order for the skill** `[synthesis]`:
  1. Duplicate the original.
  2. Coarse trim.
  3. De-clip, if the file is 32-bit float or only mildly clipped.
  4. Remove clicks and handling noise in the time domain.
  5. High-pass and any notch filters.
  6. Optional light noise reduction, listening copy only, with the profile taken after the high-pass.
  7. Final trim with buffers.
  8. Peak-normalise each segment last.

  No single practitioner states this full chain.

---

## 2. High-pass (low-cut) filter

**When to use it**
- eBird/Macaulay: filter only when needed. If low-frequency sound (wind, distant road) masks the target, use a gentle high-pass at 250 Hz or less, as low as possible. If the target bird is the loudest sound, do not filter at all. https://support.ebird.org/support/solutions/articles/48001064341
- Macaulay contest rules (= archival standard): avoid extreme editing such as noise reduction or strong filters. https://www.macaulaylibrary.org/?p=3842

**Cut-off values used by practitioners**
- WSRS newcomers' guide: a little filtering, for example removing frequencies below 100 Hz, against wind or traffic. https://wildlife-sound.org/wildlife-recording/newcomers-guide
- xeno-canto recordists commonly use 200–300 Hz against rumble. [snippet] https://xeno-canto.org/forum/topic/2306
- A xeno-canto article contributor often uses 100–250 Hz. [snippet] https://xeno-canto.org/article/315
- iNaturalist forum users suggest about 250 Hz and otherwise no editing, or about 300 Hz for birds. These are community advice, not expert advice. https://forum.inaturalist.org/t/sound-files-advice-and-examples/34963 ; https://forum.inaturalist.org/t/sounds-i-want-to-screen-out-mobile-phone-captures/69348
- Andrew Spencer:
  - Low-frequency rumble is present below roughly 300–400 Hz in all recordings; he usually cuts near 350 Hz (Raven Lite). https://earbirding.com/blog/archives/1624
  - In Audition he removes about 350–380 Hz and below. https://earbirding.com/blog/archives/1768
  - He notes many recordists keep some rumble, or merely de-emphasise it, for a natural sound. https://earbirding.com/blog/archives/1768
- Hermann Redies (xeno-canto forum): filtering outside the bird's band leaves the bird sound untouched. His example is a 1 kHz high-pass for a call spanning 2–4 kHz. He warns it can still remove non-bird sounds that matter. [snippet] https://xeno-canto.org/forum/topic/2306

**Slope**
- Audacity's high-pass offers 6/12/24/36/48 dB per octave, default 6 dB/oct, default cut-off 1000 Hz. Never leave the 1000 Hz default. https://www.audacityteam.org/manual/effects/eq-and-filters/high-pass-filter
- Spencer's smooth FFT curve: no attenuation down to about 750–800 Hz, falling to about −15 dB at 400 Hz. He prefers gradual curves because they avoid a hard "line" in the spectrum. https://earbirding.com/blog/archives/1768
- xeno-canto uploaders' remarks give values in the form "High-pass filter 250Hz/6dB" (Greater Flamingo listing) and "200Hz high pass filter, -3dB normalised (in Audacity)" (Rattling Cisticola listing). [snippet] https://xeno-canto.org/species/phoenicopterus-roseus ; https://xeno-canto.org/species/Cisticola-chiniana
- A xeno-canto forum poster suggests a gentle 3–6 dB/oct roll-off below 1 kHz for wind or road rumble. [snippet; thread not identified among topics 10185, 21688, 22311, 46385, 56077]
- Gianni Pavan accepts only a smooth high-pass filter against wind and distant traffic. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html
- Syd Curtis (2006) on brick-wall filters against wind: find the lowest bird note, then set the cut-off by ear. A cut at about 500 Hz leaves the recording sounding unnatural. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2006-12/msg00359.html
- Doug Knapp (xeno-canto): drastic sweeps leave a hollow, unnatural sound. Another user said the filtered file sounded as if played through a tube. [snippet] https://xeno-canto.org/forum/topic/2306

**Never cut into the bird's lowest harmonic**
- eBird: set the cut-off at the lowest frequency possible. https://support.ebird.org/support/solutions/articles/48001064341
- One recordist reported that a 1500 Hz high-pass removed harmonics from an Eastern Spinebill call. Another warned that harmonics are tricky with high filters, and sometimes with low ones too. [snippet] https://xeno-canto.org/forum/topic/2306
- A xeno-canto administrator advises using a spectrogram ("spectral view") while filtering, because it shows where the harmonics are. [snippet; thread not identified, possibly https://www.xeno-canto.org/forum/topic/919]
- A xeno-canto user now filters with a lighter hand than before, citing the occasional low-frequency background species that gets chopped up. [snippet; thread not identified, possibly https://www.xeno-canto.org/forum/topic/37235]
- Gregory O'Drobinak: a low cut does not affect bird sounds, apart from low ones like Ruffed Grouse drumming. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2014-06/msg00074.html

**Low-fundamental species** (frequencies from bioacoustic literature, to set species-aware ceilings)
- Eurasian Bittern boom: fundamental about 150 Hz. A 250 Hz high-pass would remove it. https://bioacoustics.info/article/monitoring-booming-bitterns-botarus-stellaris-acoustic-triangulation-abstract
- Ruffed Grouse drumming: below 100 Hz. https://www.frontiersin.org/10.3389/conf.fnbeh.2012.27.00189/event_abstract
- Cassowaries: booms down to 32 Hz (Southern) and 23 Hz (Dwarf). [snippet of Mack & Jones 2003, Auk 120:1062] https://bioone.org/journals/the-auk/volume-120/issue-4/0004-8038(2003)120[1062:LVBCCS]2.0.CO;2/LOW-FREQUENCY-VOCALIZATIONS-BY-CASSOWARIES-CASUARIUS-SPP/10.1642/0004-8038(2003)120[1062:LVBCCS]2.0.CO;2.full
- Ring Dove coo: an almost pure tone at about 600 Hz. [snippet of Fletcher et al. 2004] https://www.phys.unsw.edu.au/music/people/publications/Fletcheretal2004.pdf
- Eurasian Eagle-Owl hoot: about 250–350 Hz. Weak source (general-audience fact sheet); verify. https://www.bilderreich.de/1556/fact-sheet-eagle-owl-bubo-bubo.html
- `[NOT SOURCED]` A practitioner-published table of high-pass cut-offs per species group (owls, doves, bitterns, grouse). None was found. The rule recordists actually state is the one above: stay well below the lowest component, or do not filter.

---

## 3. Low-pass (high-cut) filter

- Pavan accepts a smooth low-pass only to reduce hiss above the frequencies of interest. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html
- David Brinicombe asks why anyone would filter high frequencies at all, since many wildlife sounds live there. He recommends recording flat. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2014-06/msg00074.html
- Bird sound quality includes many overtones that filtering easily distorts or removes. [snippet] https://xeno-canto.org/forum/topic/2306
- eBird/Macaulay mention only high-pass filtering, never low-pass. https://support.ebird.org/support/solutions/articles/48001064341
- `[NOT SOURCED]` Any practitioner number for a safe low-pass cut-off.
- Rule for the skill `[synthesis]`: only low-pass well above the highest visible harmonic of the target and of the audible background species.

---

## 4. Noise reduction (spectral subtraction / noise-print)

**Archive stance**
- eBird/Macaulay: never on archive uploads. https://support.ebird.org/support/solutions/articles/48001064341
- xeno-canto: strongly discouraged by admins and many members. A forum reply states XC advises against all filtering and EQ, and strongly against noise reduction. [snippet] https://xeno-canto.org/forum/topic/46385 (thread attribution unverified) ; https://xeno-canto.org/forum/topic/2306

**Strength (where it is used, for listening copies)**
- Doug Von Gausig (naturerecordists moderator, 2002): use noise reduction gently. He stays under 10 dB; above that the artifacts become objectionable. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2002-06/msg00071.html
- Greg Simmons (2008): often 3–6 dB of reduction is all that is needed for a perceived improvement. Compare against the original (A/B). https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-06/msg00325.html
- SteveG (Adobe Audition community expert): no more than about 6 dB per pass. Start at a high FFT size, then mid, then low. [general audio, not birds] https://community.adobe.com/t5/audition-discussions/ambient-remnants-after-noise-reduction/td-p/10897981
- xeno-canto users report 5–10 dB in Audacity. [snippet] https://xeno-canto.org/forum/topic/2306
- Audacity defaults: Noise reduction 6 dB, Sensitivity 6, Frequency smoothing 6 bands. Use the lowest value that reduces noise acceptably. https://manual.audacityteam.org/man/noise_reduction.html
- Audacity's feature page suggests 12 dB / 6 / 3 as a starting point. [snippet] https://www.audacityteam.org/features/noise-reduction/
- iZotope: reduce until artifacts appear, back off until they disappear, then back off a bit more. https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes

**Artifacts (vocabulary to detect and avoid)**
- "Musical noise", "tinkly bells", "bird song": random short tonal bursts, when the noise floor is underestimated. https://manual.audacityteam.org/man/noise_reduction.html
- "Birdies" (short whistles on transients) and a gurgling, underwater quality. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-06/msg00325.html
- Watery or whooshing sounds on sibilants; "space monkeys". https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes
- Peter Shute's report (in the Pavan thread):
  - Hiccups and funny noises when the profile included bird sound.
  - Reverb removed, so the recording sounded lifeless.
  - Bursts of hiss on each side of loud calls.
  - https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html
- Rob Danielson: dulls the edges of high-pitched sounds and makes the recording less airy. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2009-10/msg00019.html
- Spencer: Audition hiss reduction suits clear, lightly modulated whistles. It distorts broadband or noisy calls unacceptably, so he uses it only for heavy water or wind noise behind a clear vocalisation. His settings:
  - precision 40
  - transition width 7 dB
  - spectral decay 65 %
  - noise-floor adjust 8–11
  - https://earbirding.com/blog/archives/1768
- Over-filtering a noisy recording gives a hissy, tinny tone; filter less. https://earbirding.com/blog/archives/1624
- Krause (2009): milder noise reduction keeps more of the original context. Heavy processing destroys stereo/M-S spatial imaging and fine biophony detail. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2009-03/msg00009.html
- `[NOT SOURCED]` The term "phasiness" in bird-recording sources.

**One pass or several light passes**
- Scott Fraser: two or more much lighter passes usually give fewer artifacts than one heavy pass. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-09/msg00310.html
- iZotope: works best used multiple times at subtler values. https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes
- SteveG: 3–4 very light passes, with a fresh noise sample each time. https://community.adobe.com/t5/audition-discussions/ambient-remnants-after-noise-reduction/td-p/10897981

**Noise profile**
- Take it from a region containing only noise. Longer is better, at least 2048 samples. Duplicating a short noise clip does not help. https://manual.audacityteam.org/man/noise_reduction.html
- For different noise types, profile and reduce one type at a time. https://manual.audacityteam.org/man/noise_reduction.html
- Choose a segment with plenty of noise and no sounds of interest. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-06/msg00325.html
- Profiling a section that contains bird sound caused artifacts. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html
- Industry tip: record 20–30 s of pure noise in the field if you expect to need noise reduction. [snippet] https://www.izotope.com/en/learn/matt-mccorkle-rx-for-sound-design
- Take the profile after the high-pass, so it matches what the denoiser sees. `[synthesis]` This is consistent with Fraser's order; no source states it explicitly.

**Protecting faint background species**
- eBird: do not remove background birds, insects, raindrops or other natural sounds. https://support.ebird.org/support/solutions/articles/48001064341
- Audacity "Residue" check: listen to what would be removed. If recognisable bits of the wanted sound are in it, Reduction or Sensitivity is too high. Use this to check that faint species survive. https://manual.audacityteam.org/man/noise_reduction.html
- Redies: even out-of-band filtering can remove non-bird sounds that matter. [snippet] https://xeno-canto.org/forum/topic/2306

---

## 5. Notch / band-stop (insects, frogs, hum, engines)

- **Insect band (Spencer, Audition FFT filter):**
  - Measure the band's lower and upper edges on the spectrogram (example 2500–3500 Hz).
  - Put a notch point at the midpoint (3000 Hz) at about −25 dB, with the edge points at 0 dB.
  - The filter can be applied to marquee-selected time sections only.
  - Beware tropical insects whose band overlaps the bird.
  - https://earbirding.com/blog/archives/1768 ; https://earbirding.com/blog/archives/1624
- **Cicadas:** xeno-canto admin Sander Pieterse sometimes filters cicadas, but only in bands separate from the bird. [snippet] https://www.xeno-canto.org/forum/topic/919
- **Machine whine:** Brinicombe used a notch for a specific interfering tone, a grain-mill whine at 780 Hz. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2014-06/msg00074.html
- **Mains hum:**
  - A WSRS web article found a narrow 50 Hz comb filter (which removes narrow bands) worked on transformer hum. Broad high-pass cuts at 550 Hz and 2550 Hz removed bass but left much of the traffic rumble. [snippet; page now 404] https://www.wildlife-sound.org/resources/equipment?view=article&id=287:limits-of-filtering&catid=2
  - A user who tried those WSRS-suggested filters found only 1–2 could be applied before most of the recording was lost. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2011-05/msg00065.html
- **Hum before noise reduction:** iZotope removes hum before broadband de-noise, because tonal noise degrades noise reduction. https://www.izotope.com/en/learn/order-of-audio-repair-operations.html
- **Traffic in the bird's band:** Michener's example has a robin above about 800 Hz and car noise from about 30–50 Hz up to 1200+ Hz. Use one gradual compromise curve with no gain above 0 dB, and avoid −40 dB vertical walls, which sound harsh. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2004-06/msg00078.html
- **Frogs:** `[NOT SOURCED]` frog-specific notch guidance. Apply the insect-band method only where bands do not overlap the target.

---

## 6. Clicks, handling noise, wind, clipping: what can and cannot be repaired

**Handling noise, clicks and interruptions (repairable in the time domain)**
- Trim handling noise at the start and end. For significant interruptions inside long recordings (loud walking, extreme handling, vehicles louder than the target), you may cut them and insert 1 s of silence. https://support.ebird.org/support/solutions/articles/48001064341
- Spencer: replace the noisy span with a clean sliver of identical length copied from nearby (Audition Mix Paste → Replace, or Spot Healing). This keeps the natural timing between calls. https://earbirding.com/blog/archives/1768 ; https://earbirding.com/blog/archives/1624
- Michener: measure the gap in milliseconds and paste quiet audio of the same length. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2004-06/msg00078.html
- Scott Fraser rates iZotope RX Spectral Repair as outstanding for impulse noises. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2009-10/msg00028.html
- iZotope: remove clicks manually where possible rather than batch de-clicking. https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes
- Cut at zero crossings, or put a short fade-in at the edit, to avoid clicks. https://manual.audacityteam.org/man/fade_and_crossfade.html

**Wind (partly repairable)**
- Low-cut below about 100 Hz (WSRS). https://wildlife-sound.org/wildlife-recording/newcomers-guide
- Brick-wall high-pass set just below the lowest bird note (Syd Curtis). https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2006-12/msg00359.html
- Vicki Powys's trick: mix back looped quiet ambience to hide the filtering. It is only for pleasant listening and is not acceptable for science. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2006-12/msg00359.html
- A bass-cut while recording stops wind overloading the input. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2014-06/msg00074.html
- `[NOT SOURCED]` An explicit practitioner statement that wind buffeting inside the bird's band cannot be repaired. Implied by the above.

**Clipping and distortion (repairable only in limited cases)**
- Record so the loudest target peaks at about −12 dB. Above 0 dB the recording distorts. https://support.ebird.org/support/solutions/articles/48001064298-sound-recording-tips
- With modern 32-bit recorders, overloaded recordings can be recovered; with older devices they cannot. https://support.ebird.org/support/solutions/articles/48001064298-sound-recording-tips ; https://support.ebird.org/support/solutions/articles/48001279641
- 32-bit-float "over-loaded" files survive editing, unlike 24-bit. [snippet] https://xeno-canto.org/article/261
- A commenter warns that a saturated microphone or preamp cannot be fixed whatever the file format. [snippet] https://www.xeno-canto.org/article/249
- Dan Dugan: plug-ins can partly rebuild cut-off peaks. Severe overload with peak inversion and blanked intervals is effectively lost; fix the gear instead. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2010-03/msg00257.html
- De-clip comes first in any repair chain, because later processing magnifies clipping damage. https://www.izotope.com/en/learn/order-of-audio-repair-operations.html

---

## 7. Spectral editing (removing a cough, a car, a background bird)

**Archival versions**
- eBird: editors can "erase" background birds, insects, raindrops and stomach growls, but you should not. Such manipulation can make recordings unusable for research or sound unnatural. Only time-domain removal of major interruptions, with silence inserted, is sanctioned. https://support.ebird.org/support/solutions/articles/48001064341
- eBird: do not add blank audio or manufacture background sound. https://support.ebird.org/support/solutions/articles/48001064341
- Redies: removing noise in the same band as the bird is unlikely without altering the sound itself. He cites evidence that birds discriminate waveforms that humans cannot. [snippet] https://xeno-canto.org/forum/topic/2306
- Spencer (Earbirding, for his own uploads): uses Mix-Paste or Spot Healing for handling noise and speech, but keeps other birds, wing noise and the bird's own movements. He prefers a realistic setting over a sterile one. https://earbirding.com/blog/archives/1768
- Brinicombe: for birdsong, timing and phrasing must stay intact because recordings get analysed. Cuts can be marked with a brief fade-in/fade-out. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-04/msg00172.html
- Dan Lane (LSU, xeno-canto), describing one of his edited cuts: timing unchanged, but noise reduced, as were un-needed high and low frequencies. Experienced recordists state what they did per recording. [snippet; thread probably https://xeno-canto.org/forum/topic/45057, unverified]
- xeno-canto remarks of the "traffic din lessened by filtering, still audible" or "wind and talking edited out" kind are common on Dan Lane's contributor listing. The snippet did not confirm which of these recordings are his own. [snippet] https://xeno-canto.org/contributor/WOEAFQRMUD?dir=0&order=length

**Artistic or listening versions**
- Spectral editing suits short-duration sounds: keys, car doors, squeaks. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-06/msg00325.html
- WSRS guide: removing a barking dog or passing motorbike may be worthwhile. Recordists disagree on how far to go. https://wildlife-sound.org/wildlife-recording/newcomers-guide
- Gordon Hempton (2011): recordings that are edited, EQ'd or mixed across times or places "should be clearly marked as such". He compares this to photoshopping. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2011-07/msg00245.html
- Keith Smith and Klas Strandberg (2012):
  - Smith warns that RX could give a "green-screened" bird call.
  - Smith proposes labels like "Not Edited" or "Denoised Only", on the model of the SPARS codes printed on CDs.
  - Strandberg wants filtered files labelled.
  - https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-12/msg00117.html
- Martyn Stewart describes isolating a frog by removing the insect sounds, made possible by digital separation tools. [snippet, podcast summary] https://www.buzzsprout.com/2352824/episodes/15624333-creative-conversations-with-louis-vi
- `[NOT SOURCED]` Lang Elliott's own editing rules. Only a secondary note was found: his soundscapes are edited and produced by him (Audubon). https://audubon.org/news/lose-yourself-lang-elliots-immersive-soundscapes-american-west

---

## 8. Normalisation, fades, silence before and after

**Peak target**
- Macaulay/eBird: peak-normalise the loudest target sound to −3 dB (dBFS). Human voice announcements go to −10 dB. Normalise each segment within a file separately. https://support.ebird.org/support/solutions/articles/48001064341 ; https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/
- Since January 2026, Macaulay auto-normalises the web stream and spectrogram (not the original) to −3 dB peak. It is plain gain, not compression or limiting. Uploads before 2026 are not yet processed. https://support.ebird.org/support/solutions/articles/48001279641
- Macaulay contest standard: −3 dB peak; no more than 3 s before the first and after the last vocalisation; uncompressed WAV, ≥48 kHz/24-bit encouraged. https://www.macaulaylibrary.org/?p=3842
- xeno-canto: there is no official target. Contributors commonly use −3 dB, some −6 dB. In topic 20474 one user argued for 0 dB, another warned that amplifying raises the hiss, and an admin said unfiltered recordings are fine. [snippet] https://xeno-canto.org/forum/topic/20474
- Spencer:
  - Amplify little when the bird is loud.
  - He rarely amplifies beyond 4–5× (about +12 to +14 dB) because hiss rises too.
  - He did not amplify a low-SNR example at all.
  - https://earbirding.com/blog/archives/1624 ; https://earbirding.com/blog/archives/1768
- iNaturalist users suggest −6 dB rather than −3 dB when SNR is poor. They are community users, not experts. https://forum.inaturalist.org/t/sound-files-advice-and-examples/34963

**Silence before and after**
- eBird: a lead-in of a few seconds of background before the first target sound, and a few seconds after the last one if there is nothing louder there. Shorten either if handling noise or a loud other species intrudes. https://support.ebird.org/support/solutions/articles/48001064341
- Macaulay tutorials: exactly 3 s; 1 s when a clean 3 s is not available. https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/
- Join recordings of the same individual with 1 s of silence. Upload different individuals separately. https://support.ebird.org/support/solutions/articles/48001064341
- Keep long continuous recordings intact, because the gaps carry information. https://support.ebird.org/support/solutions/articles/48001064341
- Merlin and eBird mobile: trim, but not too tightly. https://support.ebird.org/support/solutions/articles/48001064305 ; https://support.ebird.org/support/solutions/articles/48001214056

**Fades**
- Not mentioned in any Macaulay or eBird guideline. https://support.ebird.org/support/solutions/articles/48001064341
- Brinicombe: a brief fade-in and fade-out marks cuts; no duration given. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-04/msg00172.html
- Audacity manual: cut at zero crossings, or use a short linear fade-in to avoid a click. Lengths are a judgment call. https://manual.audacityteam.org/man/fade_and_crossfade.html
- `[NOT SOURCED]` A bird-recordist fade length in ms. A Freesound forum poster suggests 10–50 ms in and 1–2 s out (anecdotal, not birds). https://freesound.org/forum/production-techniques-music-gear-tips-and-tricks/40949/?page=1

---

## 9. Originals, documentation, "less is more", quality ratings

**Keep originals and record what was done**
- Keep two untouched copies of each original (computer and external drive), edit a third, and keep the final edits too. Edit and save in the same format, sample rate and bit depth as recorded. Upload WAV, not MP3. https://support.ebird.org/support/solutions/articles/48001064341 ; https://www.macaulaylibrary.org/resources/audio-editing-tutorials/prepare-sound-files-in-ocenaudio/
- Never process the original. Name each processed file after the processing applied. https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes
- Michener: save every stage under a new file name (…00.wav, …01.wav). https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2004-06/msg00078.html
- Recordists keep unedited archives alongside edited versions and supply originals on request. [snippet] https://xeno-canto.org/article/315
- xeno-canto: after upload you can correct metadata but not the sound; note changes in Remarks. [snippet] https://xeno-canto.org/help/FAQ
- Document processing in Remarks or media notes.
  - Contributors note processing in remarks, for example "Amplification Peak -3.0dB, Noise Reduction 12dB, High Pass Filter 300hz 12dB". [snippet from a xeno-canto species listing; recording not identified]
  - Hempton and Strandberg want edited recordings labelled. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2011-07/msg00245.html
- Voice announcements: record species, behaviour, date, time, place, habitat, weather and equipment. Append the announcement normalised to −10 dB, or transcribe it into the notes. https://support.ebird.org/support/solutions/articles/48001064341

**Less is more**
- Archives (eBird, Macaulay, xeno-canto admins) and senior recordists (Dugan, Pavan, Spencer, Planque) all default to minimal processing. https://support.ebird.org/support/solutions/articles/48001064341 ; https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html ; https://earbirding.com/blog/archives/1768
- An admin: the best way to improve signal quality is good gain setting in the field. [snippet] https://xeno-canto.org/forum/topic/20474

**Quality ratings**
- Macaulay rates audio 1–5 stars on how loud the target is relative to everything else (wind, water, cars, insects, other birds, people). Rarity is ignored. [snippet] https://support.ebird.org/support/solutions/articles/48001064392-rating-media
  - 5 stars: very strong target, little or no background.
  - 4 stars: strong target, limited background.
  - 3 stars: good target, moderate background.
  - 2 stars: weak target, significant background or handling noise.
  - 1 star: barely audible.
- xeno-canto rates A–E:
  - A: loud and clear.
  - B: clear, but the bird is a bit distant or there is some interference.
  - C: moderately clear, or quite a lot of interference.
  - D: faint, or much interference.
  - E: barely audible.
  - Ratings are subjective. [snippet] https://xeno-canto.org/help/FAQ
- A user article (not policy) proposes SNR bands for the xeno-canto grades: A ≥50 dB, B 35–50, C 20–35, D 5–20, E ≤5 (SNR ISO/ITU). An earlier version used C = 10–30 dB. [snippet] https://xeno-canto.org/article/275 ; https://xeno-canto.org/article/273

---

## 10. Smartphone recordings (Merlin, AGC, phone processing, external mics)

**App and settings**
- eBird/Macaulay smartphone tips (modified 3 Sep 2026):
  - Use Merlin Sound ID or another app that records WAV: Voice Record Pro (iOS), RecForge II or Hi-Res Audio Recorder (Android). Avoid voice-memo apps.
  - Use the highest quality: 48 kHz (≥44.1) and 32-bit (≥24).
  - Record mono.
  - Turn AGC off and set the level manually.
  - Avoid any setting labelled suppression, noise reduction, enhance or AI.
  - Phone recordings are often quiet.
  - Record ≥30 s and add a voice note.
  - https://support.ebird.org/support/solutions/articles/48001064305
- External mics:
  - Many small phone mics make little difference; good technique matters more.
  - Highly directional mics (shotgun or parabola) connected with a simple cable or adapter make an enormous difference.
  - https://support.ebird.org/support/solutions/articles/48001064305
- Merlin workflow: do not delete the file; trim before upload; keep the original file name; for several species, trim for the main one and add the others as Additional Species. https://support.ebird.org/support/solutions/articles/48001214056
- The eBird mobile app accepts Merlin and other recording-app audio from August 2026. [snippet] https://support.ebird.org/en/support/solutions/articles/48000825713-uploading-media
- All About Birds (Cornell): aim for peaks between −6 and −12 dB; never let peaks hit 0 dB. [snippet; page returned 403] https://www.allaboutbirds.org/news/?p=26680
- An eBird news piece, "Open Mic: a better and simpler way to record bird sounds with smartphones", exists but was blocked. The snippet says built-in apps record MP3 or M4A and lose acoustic data. [snippet] https://ebird.org/camerica/news/open-mic-a-better-and-simpler-way-to-record-bird-sounds-with-smartphones

**Android unprocessed source and external mics**
- Android CDD, UNPROCESSED audio source:
  - Any processing (AGC, high-pass, echo cancellation, etc.) must be disabled; only a level multiplier is allowed.
  - Response must be ±10 dB from 100 Hz–7 kHz, ±20 dB from 5–100 Hz, and ±30 dB from 7–22 kHz.
  - Phone mics are therefore not flat at the band edges, even when unprocessed.
  - Apps must choose this source explicitly; phones without support report null.
  - https://android.googlesource.com/platform/compatibility/cdd/+/refs/tags/android-9.0.0_r9/5_multimedia/5_11_unprocessed-audio.md
- USB external mic pitfall: in one app a USB mic triggered time-expansion (bat) mode, so spectrograms showed almost nothing below 1 kHz. Check the recording mode. [snippet] https://xeno-canto.org/article/252

**Phone files in practice (iNaturalist users)**
- Over-processed phone files are common.
- Compressed files lost the top of a robin's song.
- Amplifying a phone recording made its static very loud.
- https://forum.inaturalist.org/t/sounds-i-want-to-screen-out-mobile-phone-captures/69348 ; https://forum.inaturalist.org/t/sound-files-advice-and-examples/34963

**Suggested handling** `[synthesis]`
- Assume a phone file may already carry device high-pass or noise suppression unless the app used an unprocessed source.
- Expect self-noise to rise when normalising a quiet phone file. A −6 dB target, or less gain, may sound better for listening copies.
- Check for MP3/M4A artifacts (top-end loss) before applying any high-frequency processing.

**Not found**
- `[NOT SOURCED]` Practitioner guidance on whether USB-C audio adapters bypass the phone's AGC or noise suppression. `[field observation, one Android phone in Merlin, 127 files]` A shotgun microphone through a recorder's headphone output and a 3.5 mm-to-USB-C adapter was treated as a call microphone: ceiling ~7.4 kHz, AGC, noise gate, and line level overloaded the input (peaks up to +4 dBFS in the float files, soft-limited).
- `[NOT SOURCED]` Merlin's internal sample rate or processing.

---

## 11. Disagreements among practitioners

1. **Whether to high-pass at all.**
   - Some say only when needed: eBird/Macaulay say not at all if the bird is the loudest sound, and xeno-canto admins Planque and Vellinga say avoid where possible, since noise informs ID and birds adjust song to noise. https://support.ebird.org/support/solutions/articles/48001064341 ; https://xeno-canto.org/forum/topic/2306
   - Others high-pass routinely: Spencer always removes rumble, and many xeno-canto and iNaturalist users do. https://earbirding.com/blog/archives/1768 ; https://forum.inaturalist.org/t/sound-files-advice-and-examples/34963
   - A xeno-canto thread notes iNaturalist guidance recommends high-pass while eBird discourages it, and calls the topic hotly debated. [snippet] https://xeno-canto.org/forum/topic/46385
2. **Cut-off value.** About 100 Hz (WSRS), 100–250 Hz (xeno-canto article 315), ≤250 Hz (eBird), 200–300 Hz (xeno-canto forum), about 300 Hz (iNaturalist users), 350–380 Hz (Spencer), 1 kHz when the bird is entirely above it (Redies' example).
   - Automated-analysis literature uses 1 kHz as a default, on the claim that birds rarely vocalise below 1 kHz. That is wrong for bitterns, grouse, doves and owls, and archives do not follow it. [snippet] https://arxiv.org/pdf/1802.00535
3. **Filter shape.**
   - Gentle or smooth: Pavan, Spencer's FFT curve, Audacity 6 dB/oct.
   - Steep or brick-wall: Fraser before noise reduction, Curtis against wind, Spencer's Raven "filter out selection" box.
   - Michener warns that −40 dB vertical walls sound harsh.
   - All agree that over-filtering sounds hollow, tinny or unnatural.
4. **Remove rumble or keep it.** Spencer removes it but notes many recordists keep or merely reduce it for naturalness. https://earbirding.com/blog/archives/1768
5. **Noise reduction.**
   - Never: eBird/Macaulay; Dugan (noise-removal algorithms damage the sound irreparably); Pavan; xeno-canto advice.
   - Acceptable lightly for listening: Von Gausig <10 dB; Simmons 3–6 dB; xeno-canto users 5–10 dB; Spencer's sparing dehiss; Krause on milder levels.
   - Still disputed within xeno-canto. One member called broadband filtering on xeno-canto a little too heavy-handed. [snippet] https://xeno-canto.org/forum/topic/2306
6. **Passes.**
   - Several light passes for noise reduction: Fraser, iZotope, SteveG.
   - For EQ, one combined curve rather than stacked filters (Michener). Only 1–2 filters before the recording is destroyed (Al).
7. **Normalisation target.**
   - −3 dB (Macaulay and most uploaders), 0 dB (a xeno-canto user), −6 dB on noisy files (iNaturalist users), peaks close to but below clipping (Spencer).
   - Also whether to amplify noisy recordings at all: the xeno-canto topic 20474 debate.
8. **Removing intrusive sounds.**
   - eBird: never remove natural background (birds, insects, rain). Only cut major interruptions (vehicles louder than the target, extreme handling) and replace them with 1 s of silence.
   - WSRS: removing a dog or motorbike may be worthwhile.
   - Spencer replaces handling noise and speech but keeps natural background.
   - Artistic recordists (Elliott, Stewart) isolate subjects; Hempton insists such edits be labelled.
9. **Purpose decides.**
   - Science/ID copy vs listening copy: Syd Curtis (filtered for study, ambience-mixed for listening); Keith Smith (fitness for purpose); a xeno-canto member (less alteration for playback, more for learning recordings). [snippet; https://xeno-canto.org/forum/topic/2306 or https://xeno-canto.org/article/315]
   - Krause defends noise reduction as a restoration tool.
   - Hempton argues that unedited recordings carry a different message.
10. **Lead-in length.** Exactly 3 s (Macaulay tutorials and contest), a few seconds (eBird guideline), a little (Spencer).
11. **Fades.** Not in archive guidelines. Some recordists use brief fades to mark cuts (Brinicombe). eBird prescribes 1 s of silence between joined segments and does not mention crossfades.

---

## 12. Gaps: names and items asked for but not found

- **Macaulay staff by name** (Greg Budney, Matt Young, Jay McGowan, Gerrit Vyn): no signed editing guidance found.
  - Budney's quoted advice found concerns field technique (shotgun aim, halving distance) and appears in eBird/Audubon pages, not editing. https://www.audubon.org/magazine/beginners-guide-recording-bird-vocalizations
  - The institutional eBird/Macaulay pages above are the Cornell position.
- **Cornell Bird Academy "How to Record Bird Sounds" course content:** paywalled; not read.
- **The Sound Approach, Nature Sounds Society, British Library (current deposit rules), Paul Jeffery, Bram Piot, Patrik Åberg:** no editing guidance found online.
  - For the British Library, only Ranft 2004 (archive practice) was found.
  - The WSRS members' self-help guide "Software Based Sound Editing" is behind a login.
- **Lang Elliott, Martyn Stewart, Bernie Krause:** no explicit editing rules or settings beyond the items cited.
- **Raven Pro User's Guide filtering chapter:** not retrieved (the PDF was too large to fetch). Spencer's Raven Lite workflow (band "filter out selection", amplify by multiplier) is the only Raven-specific practice cited.
- **Bioacoustics journal methods papers on editing archival recordings:** none found. Kettle & Vielliard 1991 (Bioacoustics 3:235–238) is a documentation standard, not editing guidance (cited by Ranft 2004).
- **The term "phasiness", fade lengths in ms, low-pass cut-off numbers, per-species high-pass table, frog-specific notches, USB-C adapter behaviour:** see `[NOT SOURCED]` markers above.

---

## Sources

**Cornell Lab: Macaulay Library / eBird**
- eBird Help Center: Audio preparation and upload guidelines (modified 23 Mar 2026). https://support.ebird.org/support/solutions/articles/48001064341
- eBird Help Center: Automatic audio normalization (Jan 2026). https://support.ebird.org/support/solutions/articles/48001279641
- eBird Help Center: Sound recording tips (modified 17 Dec 2025). https://support.ebird.org/support/solutions/articles/48001064298-sound-recording-tips
- eBird Help Center: Smartphone recording tips (modified 3 Sep 2026). https://support.ebird.org/support/solutions/articles/48001064305
- eBird Help Center: Merlin Sound ID best practices (modified 25 Aug 2026). https://support.ebird.org/support/solutions/articles/48001214056
- eBird Help Center: Rating media. https://support.ebird.org/support/solutions/articles/48001064392-rating-media
- eBird Help Center: Uploading media. https://support.ebird.org/en/support/solutions/articles/48000825713-uploading-media
- eBird news: Open Mic, smartphone recording (not readable). https://ebird.org/camerica/news/open-mic-a-better-and-simpler-way-to-record-bird-sounds-with-smartphones
- Macaulay Library: Audacity tutorial. https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/
- Macaulay Library: Ocenaudio tutorial. https://www.macaulaylibrary.org/resources/audio-editing-tutorials/prepare-sound-files-in-ocenaudio/
- Macaulay Library: Audition tutorial. https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audition/
- Macaulay Library: Qualifying recordings for Macaulay Library contests. https://www.macaulaylibrary.org/?p=3842
- All About Birds: How to Record Bird Sounds With Your Smartphone. https://www.allaboutbirds.org/news/?p=26680
- Audubon: A Beginner's Guide to Recording Bird Vocalizations (quotes Greg Budney). https://www.audubon.org/magazine/beginners-guide-recording-bird-vocalizations

**xeno-canto** (all via search snippets: the site blocks automated fetching)
- FAQ (quality ratings A–E; editing after upload). https://xeno-canto.org/help/FAQ
- Forum topic 2306, "Noise reduction/filtering" (Bob Planque, Hermann Redies, Doug Knapp, Mike Nelson, James Ray). https://xeno-canto.org/forum/topic/2306
- Forum topic 46385 (eBird vs iNaturalist filtering debate). https://xeno-canto.org/forum/topic/46385
- Forum topic 20474, "Remove clicks, amplify, remove DC offset" (amplification/normalisation debate). https://xeno-canto.org/forum/topic/20474
- Forum topic 919 (Sander Pieterse, administrator). https://www.xeno-canto.org/forum/topic/919
- Article 315 (soundscapes and noise; contributor comments). https://xeno-canto.org/article/315
- Article 216, "Audacity – a quick guide to filters" (2017). https://www.xeno-canto.org/article/216
- Articles 273 and 275 (SNR as an aid to A–E rating). https://xeno-canto.org/article/273 ; https://xeno-canto.org/article/275
- Article 252, "Recording with your Android-smartphone". https://xeno-canto.org/article/252
- Articles 249 and 261 (32-bit float recording and editing). https://www.xeno-canto.org/article/249 ; https://xeno-canto.org/article/261
- Dan Lane contributor page (processing remarks). https://xeno-canto.org/contributor/WOEAFQRMUD?dir=0&order=length
- Forum topic 45057 (probable location of Dan Lane's post on his processing; unverified). https://xeno-canto.org/forum/topic/45057
- Species listings with processing remarks: Greater Flamingo https://xeno-canto.org/species/phoenicopterus-roseus ; Rattling Cisticola https://xeno-canto.org/species/Cisticola-chiniana

**Recordists' own writing**
- Andrew Spencer (Earbirding, 23 Mar 2010): Editing Sounds in Adobe Audition. https://earbirding.com/blog/archives/1768
- Andrew Spencer (Earbirding, 19 Mar 2010): Editing Sounds in Raven Lite. https://earbirding.com/blog/archives/1624
- Doug Von Gausig (naturerecordists, 15 Jun 2002): noise reduction under 10 dB. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2002-06/msg00071.html
- Marty Michener (naturerecordists, 22 Jun 2004): FFT filter technique. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2004-06/msg00078.html
- Syd Curtis (naturerecordists, 25 Dec 2006): wind, brick-wall filter, ambience mixing. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2006-12/msg00359.html
- Greg Simmons (naturerecordists, 22 Jun 2008): noise printing 3–6 dB; artifacts; spectral editing. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-06/msg00325.html
- Scott Fraser (naturerecordists, 17 Sep 2008): high-pass before noise reduction; multiple light passes. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2008-09/msg00310.html
- Bernie Krause (naturerecordists, 1 Mar 2009): noise reduction as a tool; context. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2009-03/msg00009.html
- Scott Fraser (naturerecordists, 1 Oct 2009): RX Spectral Repair for impulses. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2009-10/msg00028.html
- Rob Danielson (naturerecordists, 1 Oct 2009): noise reduction dulls high-pitched edges. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2009-10/msg00019.html
- Dan Dugan (naturerecordists, 20 Mar 2010): repairing clipping. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2010-03/msg00257.html
- "Al" (naturerecordists, 4 May 2011): limits of WSRS-suggested filters. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2011-05/msg00065.html
- Gordon Hempton (naturerecordists, 29 Jul 2011): label edited recordings. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2011-07/msg00245.html
- Gianni Pavan, also quoting Dan Dugan and Peter Shute (naturerecordists, 10 Feb 2012): acceptable filtering; noise-reduction artifacts. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-02/msg00060.html
- David Brinicombe (naturerecordists, 20 Apr 2012): editing integrity; fades mark cuts. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-04/msg00172.html
- Klas Strandberg / Keith Smith (naturerecordists, 15 Dec 2012): labelling; "green-screened" calls. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2012-12/msg00117.html
- Gregory O'Drobinak / David Brinicombe (naturerecordists, 11 Jun 2014): low cut, notch, don't low-pass. https://cgi.cse.unsw.edu.au/~cs6714/bio/archives/html/naturerecordists/2014-06/msg00074.html

**Societies and archives**
- Wildlife Sound Recording Society: Newcomers Guide. https://wildlife-sound.org/wildlife-recording/newcomers-guide
- Wildlife Sound Recording Society: "Limits of filtering" (now 404). https://www.wildlife-sound.org/resources/equipment?view=article&id=287:limits-of-filtering&catid=2
- Richard Ranft (British Library) et al. 2004, "Natural sound archives: past, present and future", An. Acad. Bras. Ciênc. 76(2). https://scielo.br/j/aabc/a/LHbZZKHYBkXX6kmFmyVBTLn/?lang=en
- IASA-TC 03, The Safeguarding of the Audiovisual Heritage (4th ed. 2017), section 8. https://iasa-web.org/node/905 ; v3 PDF: https://www.concernedhistorians.org/content_files/file/et/124.pdf

**Software documentation and industry restoration practice**
- Audacity Manual: Noise Reduction. https://manual.audacityteam.org/man/noise_reduction.html
- Audacity Manual: High-Pass Filter. https://www.audacityteam.org/manual/effects/eq-and-filters/high-pass-filter
- Audacity Manual: Fade and Crossfade. https://manual.audacityteam.org/man/fade_and_crossfade.html
- Audacity: Noise reduction feature page. https://www.audacityteam.org/features/noise-reduction/
- iZotope: Order of Operations: Audio Repair. https://www.izotope.com/en/learn/order-of-audio-repair-operations.html
- iZotope: 8 common audio restoration mistakes. https://www.izotope.com/en/learn/8-common-audio-restoration-mistakes
- iZotope: RX and sound design, with Matt McCorkle. https://www.izotope.com/en/learn/matt-mccorkle-rx-for-sound-design
- Adobe Community (SteveG): ambient remnants after noise reduction. https://community.adobe.com/t5/audition-discussions/ambient-remnants-after-noise-reduction/td-p/10897981
- Android Compatibility Definition, section 5.11, Capture for Unprocessed. https://android.googlesource.com/platform/compatibility/cdd/+/refs/tags/android-9.0.0_r9/5_multimedia/5_11_unprocessed-audio.md

**Species frequency references**
- Tauchert & Frommolt 2012, Bioacoustics 21:83 (bittern boom, about 150 Hz). https://bioacoustics.info/article/monitoring-booming-bitterns-botarus-stellaris-acoustic-triangulation-abstract
- Corfield & Iwaniuk 2012 (Ruffed Grouse drumming, below 100 Hz). https://www.frontiersin.org/10.3389/conf.fnbeh.2012.27.00189/event_abstract
- Mack & Jones 2003, Auk 120:1062 (cassowary, 23–32 Hz). https://bioone.org/journals/the-auk/volume-120/issue-4/0004-8038(2003)120[1062:LVBCCS]2.0.CO;2/LOW-FREQUENCY-VOCALIZATIONS-BY-CASSOWARIES-CASUARIUS-SPP/10.1642/0004-8038(2003)120[1062:LVBCCS]2.0.CO;2.full
- Fletcher et al. 2004 (Ring Dove coo, about 600 Hz). https://www.phys.unsw.edu.au/music/people/publications/Fletcheretal2004.pdf
- Eagle-owl fact sheet (weak source). https://www.bilderreich.de/1556/fact-sheet-eagle-owl-bubo-bubo.html
- Brown et al. 2018, arXiv (1 kHz high-pass heuristic in automated analysis; contrast only). https://arxiv.org/pdf/1802.00535

**Community (non-expert; used only for context)**
- iNaturalist Forum: Sound files: advice and examples. https://forum.inaturalist.org/t/sound-files-advice-and-examples/34963
- iNaturalist Forum: Sounds – I want to screen out mobile phone captures. https://forum.inaturalist.org/t/sounds-i-want-to-screen-out-mobile-phone-captures/69348
- Freesound Forum: fades thread. https://freesound.org/forum/production-techniques-music-gear-tips-and-tricks/40949/?page=1
- Buzzsprout podcast "A Life in Sound": Martyn Stewart with Louis VI. https://www.buzzsprout.com/2352824/episodes/15624333-creative-conversations-with-louis-vi
