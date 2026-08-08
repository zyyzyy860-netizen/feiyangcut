# Quality gates

## Technical invariants

- Source width and height stay locked unless reframing is explicitly requested.
- Source frame rate stays locked; do not silently convert 60 fps to 30 fps.
- Required audio remains present with the expected channel layout.
- Rendered duration matches the sum of keep ranges within two frames or 150 ms.
- Delivery file is H.264/AAC with a broadly compatible pixel format unless another master format is requested.

## Content checks

- No repeated take remains unless repetition is intentional.
- No approved sentence is missing.
- Names, numbers, model names, dates, and claims match approved sources.
- Evidence cards retain a readable source label.

## Caption checks

- No missing caption over intended speech.
- No caption appears materially after its spoken phrase.
- Drift is checked in at least three regions of the timeline.
- Captions avoid the face and platform controls.
- Lines break by meaning and remain readable at phone size.

## Visual checks

- The opening has a readable first frame and a decisive visual change in the first four seconds.
- Presenter crops keep the full head unless the chosen shot intentionally changes framing.
- Motion supports one idea per shot and holds long enough to read.
- Black or frozen intervals are intentional and not render failures.

## Audio checks

- No cut pop, missing channel, clipping, or accidental long silence.
- Dialogue remains dominant over music.
- Integrated loudness is reviewed against the target; warnings are not blindly normalized away.

