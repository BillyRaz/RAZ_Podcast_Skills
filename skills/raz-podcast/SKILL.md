---
name: raz-podcast
description: Prepare and verify vertical podcast reels and landscape episode assets in Premiere Pro with the RAZ Studio workflow. Use for Urdu and English transcription, Roman Urdu word highlights, B-roll, two-frame covers, and separate day-folder MP4 exports.
---

Read studio-root.txt beside this file when installed. Otherwise use the repository two directories above. Work from that root and read AGENTS.md and docs/WORKFLOW.md. Use the repository virtual environment. For a missing installation, follow README.md.

For landscape episodes, use the configured workspace's docs/LONGFORM.md and app.py longform commands separately from reel assembly. Confirm the saved revision, sequence, export range and permitted changes. Review competing source matches and chapter titles manually. For tags only, generate the two PNGs and leave audio, intro, gaps, timeline and end card untouched. Never write a Premiere project with these tools.

1. Identify the requested project, sequence, marked range and destination. Inspect the live host and recent editorial changes. Check FPS, track locks, muted and disabled clips, source filenames and trims. Stop on conflicting identities. Never reuse a previous day's sequence IDs.
2. Use app.py snapshot and planner. Compare detected audio runs with the intended reels. Keep native edits, linked audio, effects, gaps and camera tracks. Use a fresh review copy for writes.
3. Transcribe the original source locally. Map word midpoints through each clip's in point. Listen to uncertain passages and repeated refrains. Review every REVIEW token and preserve the original word IDs. Recheck titles against the recording. When the title and audio disagree, surface the difference.
4. Render a preview, then run and validate. Keep transparent artwork clear of faces and captions. If authorized, use native, stage and assemble only on the matching review copy. Inspect before retrying a timed-out operation.
5. For covers and delivery, follow docs/DELIVERY.md. Take a distinct source still from each reel, match the existing design, verify script and part number, and check exactly two visible opening frames. Export only when requested. Report individual paths, durations, checks and unresolved issues.

## Pre-switched interviews

Before caption assembly, follow [the merged recording workflow](../../docs/MERGED-REELS.md) for speaker crops, continuous audio, graphics and two-frame covers. Run studio/merged_reels.py from the repository root.

Use the actual first-frame cover subject from each source reel. Preserve original facial pixels and expression. Composite typography separately over the source still. Do not regenerate, retouch or replace faces. Compare the cover against the source before placement.
