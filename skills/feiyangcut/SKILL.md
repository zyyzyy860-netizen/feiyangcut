---
name: feiyangcut
description: Create, revise, diagnose, render, and quality-check Chinese talking-head and evidence-led short videos with a reproducible edit plan. Use when Codex receives raw口播 footage, retakes, screenshots, logos, B-roll, or an existing cut and must remove mistakes/repetitions, align Chinese captions, preserve source resolution and frame rate, add selective Remotion/video-shotcraft motion graphics, mix audio, or produce auditable delivery artifacts for Douyin, Bilibili, Shorts, or horizontal social video.
---

# FeiyangCut

Use a local-first, reversible editing workflow. Treat AI as the planner and reviewer; use deterministic media tools for the timeline and render.

## Hard rules

1. Never overwrite source media. Put all generated files in a task-specific `edit/` or `work/` directory.
2. Create `source-manifest.json`, `media-report.json`, and `edit-plan.json` before rendering.
3. Edit speech by meaning. Do not delete every silence or filler word mechanically; preserve useful breaths and emphasis.
4. Lock source width, height, and frame rate unless the user explicitly requests a different delivery format.
5. Correct transcript text before styling captions. Review names, numbers, English product names, and pause-adjacent words.
6. Do not fix subtitle drift by guessing a global offset. Compare word times with the waveform first; apply `lead_ms` only when evidence shows a consistent offset.
7. Use evidence graphics to prove or explain. Keep third-party source labels visible and never fabricate product UI or statistics.
8. Use motion graphics selectively. One shot should communicate one visual idea; do not replace weak content with constant zooms or effects.
9. Render a preview before an expensive master. Run QA and inspect a contact sheet before delivery.

## Workflow

Read [references/workflow.md](references/workflow.md) before a complete edit. Read [references/quality-gates.md](references/quality-gates.md) before rendering or diagnosing a master. Read [references/motion-integration.md](references/motion-integration.md) when adding Remotion or video-shotcraft scenes.

### 1. Ingest

Run:

```powershell
python scripts/feiyangcut.py init "input.mp4" --project "edit"
```

Inventory all sources and record provenance. Do not upload private footage to a cloud transcription service without explicit permission.

### 2. Transcribe and review

Use local Whisper when installed:

```powershell
python scripts/feiyangcut.py transcribe "input.mp4" --output "edit/transcript.words.json" --language zh --initial-prompt "Codex, Claude Code, GitHub, Remotion"
```

Correct the resulting JSON before deriving captions or cut decisions.

### 3. Build the radio edit

Update `edit-plan.json` first. Record every keep range and why it remains. Remove false starts, repeated takes, factual errors, and only the pauses that weaken delivery. Validate before rendering:

```powershell
python scripts/feiyangcut.py validate-plan "edit/edit-plan.json"
```

### 4. Create captions

```powershell
python scripts/feiyangcut.py captions "edit/transcript.words.json" --output "edit/captions.srt" --lead-ms 0
```

Positive `lead-ms` displays captions earlier. Change it only after checking representative lines near the beginning, middle, and end; if drift changes over time, repair timestamps instead of using one offset.

### 5. Add evidence and motion

Stabilize the content cut before building motion. Use real screenshots for real products and pages. For advanced motion, use video-shotcraft shot cards as implementation references but adapt colors, typography, duration, and composition to the current video.

### 6. Render and QA

```powershell
python scripts/feiyangcut.py render "edit/edit-plan.json" --output "edit/master.mp4"
python scripts/feiyangcut.py qa "edit/master.mp4" --plan "edit/edit-plan.json" --report "edit/qa-report.json" --contact-sheet "edit/contact-sheet.jpg"
```

Do not deliver when QA reports `fail`. Review all `warn` items visually or audibly and record whether they are intentional.

## Deliverables

Deliver the master plus `edit-plan.json`, corrected transcript/captions, `qa-report.json`, `contact-sheet.jpg`, and source manifest. For substantial motion work, also preserve the Remotion project and a fast preview.

