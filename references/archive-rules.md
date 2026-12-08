# Audio processing rules: eBird / Macaulay Library and xeno-canto

**Summary for the skill:** the `archive` profile follows section 1 (trim, low-cut only when low-frequency noise masks the bird, -3 dB peak) with two deliberate departures, both defaults that can be changed: the low-cut may go up to 500 Hz (1 kHz in strong wind, always below the bird), and a light 3 dB noise reduction is applied where the background is audible. Section 1 forbids any noise reduction, so this is declared in the processing note and can be switched off per file (`"archive.nr_db": 0`). Noise reduction, notches, declipping, click repair and spectral edits belong only in the `listen` version, which must not be uploaded to eBird/Macaulay. For xeno-canto, upload the archive version, or the listen version with every step declared in Remarks (the XC team prefers no filtering).

Pages accessed: 2026-12-08. Rules are paraphrased unless in quotation marks. The "last modified" dates are the ones the pages showed.

**How reliable this is:**
- **eBird / Macaulay Library:** all pages were opened and read directly.
- **xeno-canto:** the site blocks automated fetchers. Three pages were then read in a normal browser on 2026-12-08 and are marked **[verified]**: the FAQ (A–E ratings, editing after upload), forum topic 2306 (the XC team's view on filtering) and article 216. Everything else in the xeno-canto section comes from search-engine excerpts and API documentation and stays **unverified**.

---

## 1. eBird / Macaulay Library (ML)

### Main sources
- **A** — Audio preparation and upload guidelines (last modified 23 Mar 2026): https://support.ebird.org/en/support/solutions/articles/48001064341
- **B** — AI Modification and Editing Policy (last modified 3 Aug 2026): https://support.ebird.org/en/support/solutions/articles/48001284842
- **C** — Automatic normalization of uploaded audio files (last modified 23 Jan 2026): https://support.ebird.org/support/solutions/articles/48001279641
- **D** — Uploading Media (last modified 31 Aug 2026): https://support.ebird.org/en/support/solutions/articles/48000825713
- **E** — Tagging media (recording equipment and other tags; last modified 15 Apr 2026): https://support.ebird.org/support/solutions/articles/48001064365
- **F** — Rating media (last modified 21 Apr 2023): https://support.ebird.org/support/solutions/articles/48001064392
- **G** — Smartphone recording tips (last modified 3 Sep 2026): https://support.ebird.org/en/support/solutions/articles/48001064305-smartphone-recording-tips
- **H** — Merlin Sound ID Best Practices (last modified 25 Aug 2026): https://support.ebird.org/en/support/solutions/articles/48001214056
- **I** — ML Audacity editing tutorial (undated): https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/
- **J** — ML "Why wave (.wav) files?" (undated): https://www.macaulaylibrary.org/?p=555
- **K** — ML Qualifying recordings for contests (undated): https://www.macaulaylibrary.org/?p=3842
- **L** — Upload Checklist Media (soundscapes; last modified 16 Jan 2026): https://support.ebird.org/en/support/solutions/articles/48001269559-upload-checklist-media

### General principle
- An uploaded file should be "an accurate copy of an original field recording", with minimal editing. — https://support.ebird.org/en/support/solutions/articles/48001064341
- Media must faithfully represent the sound as it was when recorded. This applies whatever tool is used, traditional or AI, and audio is held to the same standard as photos. — https://support.ebird.org/en/support/solutions/articles/48001284842
- ML prefers recordings that keep what was heard in the field, even when it is not pretty. Heavy manipulation can make a recording useless for research or make it sound unnatural. — https://support.ebird.org/en/support/solutions/articles/48001064341

### Acceptable processing
- **Trimming:**
  - Keep a lead-in and lead-out of a few seconds of background before the first and after the last target sound, and cut the rest. — https://support.ebird.org/en/support/solutions/articles/48001064341
  - The ML Audacity tutorial uses a 3-second buffer, shortened (for example to 1 s) when handling noise or another species falls inside it. — https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/
  - The contest rules allow no more than 3 s before the first and after the last vocalisation. — https://www.macaulaylibrary.org/?p=3842
- **Do not pad:** do not add blank audio or invent background sound. A short or absent lead-in is fine. — https://support.ebird.org/en/support/solutions/articles/48001064341
- **Normalising:**
  - Set the loudest target sound to a peak of -3 dB, and voice announcements to a peak of -10 dB.
  - Normalise each segment of a combined file separately.
  - Lowering the volume does not reduce noise.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341
- **Light high-pass filter or EQ:**
  - The AI policy says "Normalization and light high pass filters or EQ are acceptable." — https://support.ebird.org/en/support/solutions/articles/48001284842
  - Filters should be used only at very low levels and sparingly. — https://support.ebird.org/en/support/solutions/articles/48001284842
- **When to filter:**
  - Filter only when needed. For strong low-frequency masking (wind, distant road noise), use a gentle low-cut (high-pass) filter at the lowest frequency that works, 250 Hz or less.
  - If the target bird is the loudest sound, do not filter at all.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341
- **Combining recordings:**
  - Several recordings of the same individual can go in one file, with 1 s of silence between them.
  - Upload different individuals separately, even of the same species.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341
- **Continuous recordings:**
  - Keep long continuous recordings whole, including the silences.
  - Major interruptions (loud walking, extreme handling noise, a vehicle louder than the target) may be cut out and replaced with 1 s of silence.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341
  - See "Not found / unclear" for how this fits with policy B.
- **Voice announcements:**
  - Announcements are encouraged. If recorded as a separate file, merge them into the bird file before upload.
  - Do not upload a file that contains only an announcement.
  - If you cut the announcements, transcribe their content into the media notes.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341

### Not acceptable
- **Noise reduction of any kind:**
  - Policy B says "Any type of noise reduction, AI or otherwise, is unacceptable" and is grounds for the Over-edited tag. — https://support.ebird.org/en/support/solutions/articles/48001284842
  - Page A says "Noise reduction and other extreme editing techniques should never be used". — https://support.ebird.org/en/support/solutions/articles/48001064341
- **Heavy or extreme filtering, and synthetic or reconstructed sound:** not acceptable, because they can change or erase the diagnostic features of a vocalisation. — https://support.ebird.org/en/support/solutions/articles/48001284842
- **Removing sections of audio:** policy B says that this, like extreme filtering, goes against best practices. — https://support.ebird.org/en/support/solutions/articles/48001284842
- **Artifacts of noise reduction:** policy B names an unnaturally white background with odd blips and artifacts as the typical sign. — https://support.ebird.org/en/support/solutions/articles/48001284842
- **Removing other sounds:** do not remove other birds, insects, rain and similar sounds. Keep the recording natural. — https://support.ebird.org/en/support/solutions/articles/48001064341
- **AI:**
  - Do not upload AI-generated audio.
  - Do not use AI tools, including "enhance" features or chatbots, to alter media before upload. — https://support.ebird.org/en/support/solutions/articles/48001284842
  - On phones, avoid any app setting labelled suppression, noise reduction, enhance or AI. — https://support.ebird.org/en/support/solutions/articles/48001064305-smartphone-recording-tips
- **Effect on rating:** heavy editing that removes large parts of the audio should be rated 1 to 2 stars. The page's example, all sound above 2 kHz removed, gets 1 star. The page encourages only minimal editing, such as a gentle filter below 250 Hz when needed. — https://support.ebird.org/support/solutions/articles/48001064392

### Tags and consequences (policy B)
- **Over-edited:**
  - Applied by curators to real media edited beyond the limits, including audio that has been audibly noise-reduced or extremely filtered.
  - The media stays public, and the tag shows in Media Search and on Specimen pages.
  - The recommended fix is to upload a less-processed version.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001284842
- **Artificial:**
  - Applied to media that is fully or largely AI-generated, or so edited that it no longer reliably depicts the sound.
  - The media is removed from public outputs.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001284842
- **Escalation:**
  - A single case that is corrected has no further consequence.
  - Repeated or willful violations can lead to account restrictions, up to making the account's checklists and media non-public.
  - Fabricated media supporting a rarity is treated as a falsified record.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001284842

### Formats, size and length
- **WAV:**
  - WAV is the ML standard. Upload WAV recordings as WAV, not converted to MP3. — https://support.ebird.org/en/support/solutions/articles/48001064341
  - The Uploading Media page discourages MP3 and M4A in favour of WAV. — https://support.ebird.org/en/support/solutions/articles/48000825713
- **Non-WAV originals:** if you did not record in WAV, do not convert to WAV; switch to WAV for future recordings. — https://support.ebird.org/en/support/solutions/articles/48001064341
- **Why WAV:** MP3 and M4A are lossy and remove acoustic information. A cited 2017 study found that compression hampered peak-frequency measurement. — https://www.macaulaylibrary.org/?p=555
- **Sample rate and bit depth:**
  - Recommended: at least 48 kHz and 24-bit, or 32-bit if the recorder supports it.
  - Edit and upload at the same sample rate and bit depth as the original.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341
- **Phone apps:**
  - Use WAV, mono, 48 kHz (at least 44.1 kHz) and 32-bit (at least 24-bit).
  - Turn automatic gain control off.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064305-smartphone-recording-tips
- **File size:**
  - Up to 500 MB per file. — https://support.ebird.org/en/support/solutions/articles/48001064341 and https://support.ebird.org/en/support/solutions/articles/48000825713
  - The undated Audacity tutorial still says 250 MB; this is probably out of date. — https://www.macaulaylibrary.org/resources/audio-editing-tutorials/editing-in-audacity/
- **File count:** up to 10 audio files per species per checklist. — https://support.ebird.org/en/support/solutions/articles/48000825713
- **Length:**
  - No maximum length was found.
  - The phone guidance suggests 30 s or longer. — https://support.ebird.org/en/support/solutions/articles/48001064305-smartphone-recording-tips
  - Contest entries must be WAV and longer than 30 s. — https://www.macaulaylibrary.org/?p=3842

### Originals
- **Keep originals locally:**
  - Keep at least two unedited copies of the original files and edit only one.
  - Also keep the final edited versions.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001064341
- **What to upload:** the minimally edited file (trimmed and normalised), not a raw untrimmed dump.
  - No page asks for the raw original to be uploaded as well.
  - Merlin guidance advises against uploading continuous untrimmed recordings unless the bird vocalises throughout. — https://support.ebird.org/en/support/solutions/articles/48001214056
- **Automatic normalisation:**
  - Since January 2026, uploads are auto-normalised to a -3 dB peak. This applies only to the streaming copy and its spectrogram; the original file is not altered.
  - Auto-normalisation treats the file as a whole. So trim off loud bumps first, normalise combined segments yourself, and normalise 32-bit files that go over 0 dB yourself.
  - Source: https://support.ebird.org/support/solutions/articles/48001279641

### Equipment and other metadata (Manage Media)
- **Recording equipment:**
  - Enter the recorder and the microphone, plus any accessory that affects sound, such as a parabolic dish.
  - Shock mounts, windscreens, recording apps and tripods need not be listed.
  - The option "Apply equipment to all recordings on this checklist" copies the entry to every recording on the checklist.
  - Source: https://support.ebird.org/support/solutions/articles//48001064365
- **Other tags:**
  - Sounds: Song, Flight song, Call, Flight call, Dawn song, Duet, Mechanical sound.
  - Playback: Used or Not Used. Pishing and mobbing tapes count as "Not Used" and should be described in comments.
  - Additional Species: these must also be on the checklist.
  - Behaviours and Age/Sex.
  - Source: https://support.ebird.org/support/solutions/articles//48001064365
- **Background species:** when one file has several prominent species, trim and normalise for the main subject and list the others as Additional Species. — https://support.ebird.org/en/support/solutions/articles/48001064341
- **Media notes:**
  - Notes describe the specific file. They are set per recording: in Manage Media, each asset has its own comments field (the processing note goes there). — https://support.ebird.org/en/support/solutions/articles/48000825713
  - A quality rating should be given at upload. — https://support.ebird.org/en/support/solutions/articles/48001064341
- **Smartphones and Merlin:**
  - Merlin Sound ID records WAV and can share straight to the eBird app, which accepts audio since August 2026. Trimming happens in the upload prompts. — https://support.ebird.org/en/support/solutions/articles/48001064305-smartphone-recording-tips
  - External shotgun or parabolic microphones on phones help a lot. Avoid voice-memo apps. — https://support.ebird.org/en/support/solutions/articles/48001064305-smartphone-recording-tips
  - Keep the Merlin recording and upload it. Confirm Merlin's identifications independently. Keep the original file name and append notes to it. — https://support.ebird.org/en/support/solutions/articles/48001214056
- **Soundscapes:**
  - Upload habitat or soundscape recordings as Checklist Media, not under a species, with the audible species listed.
  - Do not upload soundscapes with significant talking, walking or handling noise.
  - Source: https://support.ebird.org/en/support/solutions/articles/48001269559-upload-checklist-media

### How to declare processing (eBird / ML)
- **No field exists:** no pages show a "processed" field or checkbox, and no tag for it is offered to uploaders.
  - The Tagging page lists equipment, sounds, playback, species, behaviour and age/sex. — https://support.ebird.org/support/solutions/articles//48001064365
  - The AI policy names no declaration step. — https://support.ebird.org/en/support/solutions/articles/48001284842
- **Over-edited is not self-declared:** it is a curator or reviewer tag. The fix it asks for is re-uploading a less-processed version.
- **No official wording:** no comment convention was found. The only related advice is to put transcribed voice-announcement content and context in the **media notes / comments** of each file.
- **Suggested convention (not an eBird rule):** state the steps briefly in the media comments, for example: "Trimmed; normalised to -3 dB; high-pass 150 Hz; no noise reduction."

---

## 2. xeno-canto (XC) — partly verified (see the [verified] marks)

Direct fetches of https://xeno-canto.org/help/FAQ and https://www.xeno-canto.org/article/117 returned "Access Denied" (bot protection) on 2026-12-08. Everything below comes from search-result excerpts of the xeno-canto URLs given, or from third-party API documentation. No exact XC wording could be checked, so nothing is quoted beyond page and section titles.

### Processing and editing
- **Upload-guide focus advice:** an "Edit for focus" item in the XC upload guide is cited in an XC forum thread: trim silent starts so the target sound appears in the first ~10 s, inside the default sonogram. — https://xeno-canto.org/forum/topic/35519
- **XC team view on filtering [verified]:**
  - In forum topic 2306 ("Noise reduction/filtering"), Bob Planqué writes that he and Willem-Pier Vellinga (the XC founders) feel strongly about avoiding filtering where possible. One of the two reasons: birds shift their song in response to background noise, so filtering hides what the bird sang against.
  - Excerpts also say he reports using only mild noise reduction himself. Other contributors accept high-pass filtering of rumble (about 100–250 Hz) outside the bird's range.
  - This is opinion, not a written rule. — https://xeno-canto.org/forum/topic/2306
- **Keep and document originals:**
  - XC article 315 and its comments argue background sound is useful data and an honest recording is the goal.
  - Commenters advise keeping the original, noting in the XC entry how much the file was altered, sharing originals on request, and keeping the effect on the sonogram minimal.
  - Community opinion, not a rule. — https://xeno-canto.org/article/315
- **Over-processing:** in an XC forum thread on a specific recording, a member flagged visible over-noise-reduction and recommended sharing the original or a high-pass-only version. The thread also says an XC administrator can replace the audio file on request. — https://xeno-canto.org/forum/topic/35519
- **FAQ on later changes [verified]:**
  - You can revise your own metadata, but should note the change in the remarks field or the recording's discussion.
  - You cannot change the sound itself after upload, and recordings are kept stable once they have an XC number. So decide the processing before uploading.
  - Source: https://xeno-canto.org/help/FAQ
- **Community filter guide [verified]:** article 216 (Stein Ø. Nilsen, 2017) links to an external Audacity guide that recommends careful filtering of low-frequency hum and rumble before upload. It is a member's article, not a rule. — https://xeno-canto.org/article/216
- **What was not found:** no official XC text on normalisation, cutting or splicing in the middle of a file, declipping, de-clicking or spectral editing.

### Background species
- **Separate field:** XC has a structured "background species" list, queried with the `also:` search tag, separate from the free-text remarks. Annotated species are added to it automatically. — https://xeno-canto.org/help/search
- **Soundscapes:** a soundscape should be at least about one minute long with two or more background species identified. — https://xeno-canto.org/help/FAQ
- **No written rule found on removal:** no XC text was found that explicitly says "do not remove background species". The site design (a background list) and the forum advice point to listing them rather than removing them.

### Upload form and metadata fields
These are inferred from recording pages and API field names; the upload form itself was not seen.
- **Fields:**
  - Recording **method**: field recording, in the hand, and so on. The allowed values depend on the taxonomic group.
  - **Automatic (unattended) recording**: yes, no or unknown.
  - Recording **device** and **microphone**.
  - **Sample rate**.
  - **Animal seen?**
  - **Playback used?** (to lure the animal).
  - **Background species**.
  - **Remarks**: free text.
  - Temperature: only for some groups.
  - Registration number of a specimen.
  - Sources: https://xeno-canto.org/help/search ; https://cantopy.readthedocs.io/en/stable/api/index.html ; https://github.com/Setosa47/xcapi
- **No processing flag:** no field for "processed / edited" was found in the API field lists. Processing is declared in the **Remarks**.

### Formats
- **WAV:** WAV uploads are accepted with sample rates up to 384 kHz; ultrasonic material is slowed 10x for playback. — https://xeno-canto.org/article/274 (an older article, about four years old)
- **MP3:** MP3 is also accepted; many recordings, including early ones, are MP3. Listeners hear an MP3 derivative; excerpts say it drops content above about 20 kHz. — https://xeno-canto.org/117 and https://xeno-canto.org/article/274
- **File size:** no current limit was found. A 2015 paper said 10 MB, which is probably out of date. — http://www.few.vu.nl/~rplanque/resources/Publications/XC-lifeclef2015.pdf
- **Bat recordings:** must be real-time. Convert time-expanded files; zero-crossing files are not accepted. — https://xeno-canto.org/help/FAQ

### Quality rating (A–E)
- **The FAQ section [verified]:** "Are there any guidelines for rating recordings?" The scale:
  - A: loud and clear.
  - B: clear, but the animal a bit distant or with some interference.
  - C: moderately clear, or considerable interference.
  - D: faint, or heavy interference.
  - E: barely audible.
  - The FAQ notes that ratings are subjective. — https://xeno-canto.org/help/FAQ
- A `q:` search tag filters by rating. — https://xeno-canto.org/help/search
- **SNR article:** an XC article, "Signal to noise ratio as a supportive tool in rating recording sound quality A-E", exists, but its content was not retrieved. — https://xeno-canto.org/article/273

### How to declare processing (xeno-canto)
- **Where:** in the free-text **Remarks** field. No dedicated "processed" field was found.
  - Equipment goes in the **device** and **microphone** fields.
  - Unattended recording goes in the **automatic recording** flag.
  - Playback goes in **playback used**.
- **No official wording found.** Recordists' remarks seen in excerpts use plain lists, for example:
  - a list of the steps applied, such as high-pass filter, some amplification, noise reduction (seen in a recording listed on https://xeno-canto.org/species/turdus-libonyana);
  - an explicit statement that no filtering, noise reduction or normalising was used (seen on another recording page via search; URL not captured).
- **Suggested convention (not an XC rule):** "Processing: trimmed; normalised to -3 dB peak; high-pass 150 Hz (gentle); no noise reduction. Unedited WAV available on request."

---

## 3. Not found / unclear
- **xeno-canto in general:** the FAQ, forum topic 2306 and article 216 were read in a browser (2026-12-08). The FAQ has no editing guidance beyond "the sound cannot be changed after upload". Still to check by hand:
  - the upload page and upload guide (the "Edit for focus" item and others; needs a login);
  - article 117 (https://www.xeno-canto.org/article/117), whose content is unknown;
  - article 273, on SNR and quality ratings (https://xeno-canto.org/article/273);
  - forum topics 2306, 10185 and 46385;
  - the Terms of Use (https://xeno-canto.org/about/terms).
- **xeno-canto, specific rules:** no confirmed official statement on whether noise reduction, normalisation or cutting is allowed, whether processing must be declared, or what the current maximum file size is.
- **eBird/ML, accepted formats:** no complete list of accepted audio formats. WAV is preferred and MP3/M4A discouraged; FLAC is not mentioned anywhere.
- **eBird/ML, unaddressed edits:** these are not mentioned explicitly:
  - maximum recording length;
  - stereo versus mono for uploads (only the phone tips say mono);
  - low-pass filtering (only the rating page penalises removing everything above 2 kHz);
  - spectral editing;
  - declipping;
  - de-clicking.
- **Declipping and click repair:**
  - Policy B bans synthetic or reconstructed sound. Declipping, which reconstructs clipped peaks, and spectral click repair may fall under it; this is an interpretation, not a stated rule.
  - The only explicit handling-noise tools are trimming at the ends, and cutting major interruptions in continuous recordings and replacing them with 1 s of silence.
- **Removing sections:** page A allows cutting major interruptions in continuous recordings (replaced by 1 s of silence). Policy B says removing sections of audio goes against best practices. How the two fit together is not explained.
- **Declaring processing on eBird/ML:** no field, tag or official comment wording for declaring processing was found.
- **Upload size:** the ML Audacity tutorial (250 MB) and the support articles (500 MB) disagree; the support article is newer.
