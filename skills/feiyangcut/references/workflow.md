# FeiyangCut workflow

## Contents

1. Project artifacts
2. Ingest and transcript
3. Semantic radio edit
4. Picture and evidence pass
5. Captions and audio
6. Preview, review, and master
7. Revision discipline

## 1. Project artifacts

Keep one canonical project directory:

- `source-manifest.json`: source path, role, ownership/provenance, optional hash.
- `media-report.json`: source codec, geometry, frame rate, duration, audio properties.
- `transcript.words.json`: corrected word and segment timestamps.
- `edit-plan.json`: keeps, captions, overlays, audio choices, locked invariants.
- `preview.mp4`: fast review copy.
- `master.mp4`: delivery render.
- `qa-report.json`: machine-readable invariant and media checks.
- `contact-sheet.jpg`: representative visual review surface.

Never let a collection of ad-hoc FFmpeg commands become the only edit record.

## 2. Ingest and transcript

Inspect every primary source. Hash user-owned originals when practical. For multiple takes, keep each source separate and assign stable source IDs.

Transcribe locally by default. Word timestamps are approximate: correct text first, then check the boundaries around retakes, long pauses, numbers, and English names. Do not infer a missing word merely because it would improve the sentence; verify against audio.

## 3. Semantic radio edit

Read the argument before cutting. Mark:

- false starts and abandoned sentences;
- repeated takes, with a reason for selecting the winner;
- factual corrections;
- dead air that weakens comprehension;
- useful breaths and pauses that should remain.

Write keep ranges into `edit-plan.json`. Keep ranges must be sorted, non-overlapping, and within the source duration. Render the spoken content cut before investing in graphics.

## 4. Picture and evidence pass

Use the presenter as the default visual anchor. Add a visual only when it proves a claim, explains a concept, or resets attention.

For each factual beat, select one:

- real source screenshot with visible attribution;
- creator-recorded product demonstration;
- self-made diagram derived from cited facts;
- licensed B-roll;
- presenter-only interpretation.

Do not use decorative footage that implies evidence it does not contain. Do not use a logo as proof of a product capability.

## 5. Captions and audio

Break Chinese captions by meaning, not a fixed character count alone. Keep a number with its unit and an English product name on one line when possible.

Check caption timing at the beginning, middle, and end. A constant delay can use `lead_ms`; changing drift requires timestamp repair or retranscription. Keep dialogue intelligible before adding music. Measure loudness after the final mix.

## 6. Preview, review, and master

Render a short range or fast preview for motion-heavy revisions. Before the master:

1. validate the plan;
2. inspect first readable frame and first spoken word;
3. inspect every cut boundary for missing or duplicated frames and audio pops;
4. review caption safe area and face obstruction;
5. review evidence source labels;
6. run QA and inspect its contact sheet;
7. watch once with sound, once muted, and once at phone size.

## 7. Revision discipline

Change `edit-plan.json` before regenerating affected output. Version meaningful milestones only: `v01-content`, `v02-visual`, `v03-master`. Do not create ambiguous files such as `final-final-2.mp4`.

