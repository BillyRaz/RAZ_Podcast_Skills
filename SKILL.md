---
name: raz-podcast-skills
description: "Plan, prepare and verify 1080x1920 podcast reels and prepare landscape episode assets for Adobe Premiere Pro on Windows. Use for source-timed Urdu or English transcription, Roman Urdu caption review and word highlights, transparent B-roll, two-frame covers and individual MP4 export checks. Requires a locally configured Windows/Python RAZ Podcast Skills workspace for execution; Premiere Pro and its local MCP panel are required only for live timeline operations."
summary: "Guarded local podcast-to-reels workflow: transcript mapping, Roman Urdu highlights, graphics XML, Premiere review and delivery verification."
version: "1.1.0"
tags: [video-editing, podcast, premiere-pro, captions]
keywords: [roman urdu, vertical reels, podcast clips, premiere pro, word highlights, b-roll]
use_cases: [Prepare podcast reel plans and caption review, Render local highlighted captions, Verify individual vertical MP4 exports]
---

# RAZ Podcast Skills

## Scope and prerequisites

This is an agent playbook for a buyer's own editing workstation, not a hosted editing service, Premiere plug-in, autonomous video generator or remote rendering server. Supported production profile: Windows 10/11 x64, Python 3.12, PowerShell, write access to a local working folder and the installed Segoe UI Black Italic caption font (C:\Windows\Fonts\seguibli.ttf). Python package requirements are declared in `requirements.txt`. See [README.md](README.md) for the manual local setup and [docs/WORKFLOW.md](docs/WORKFLOW.md) for the workflow.

| Capability | Additional requirements |
| --- | --- |
| Offline plan, caption graphics and XML | Local RAZ Podcast Skills workspace, supplied transcript/snapshot or synthetic example, Pillow, NumPy, OpenCV |
| Source transcription | User-owned recording, optional `requirements-asr.txt` and a locally installed compatible CTranslate2 Whisper model; local CPU by default, compatible GPU runtime optional |
| Motion overlay rendering and MP4 validation | FFmpeg and FFprobe on PATH |
| Live snapshot and timeline assembly | Licensed Premiere Pro, compatible Node.js and the separately configured local Adobe Premiere Pro MCP server and matching CEP panel; reference configuration Premiere 23.2 and adobe-premiere-pro-mcp 1.3.0 |
| Optional artwork | User-approved image assets; separately installed Raz_Vector is optional |

The packaged source is provided for review. Marketplace delivery is instructions and text references, not a turnkey installer or a persistent local checkout. For execution, the buyer must already have the matching local RAZ Podcast Skills workspace, with dependencies configured. Ask them for the workspace location if it is not evident. Do not fetch, install or run downloaded code, recreate marketplace-distributed files on disk, change OS settings, or start an external service automatically. If the local workspace or tools are missing, provide the plan and requirements and stop before execution. A buyer may arrange their existing local workspace separately using the public GitHub project and official dependency sources. Do not assume that a cloud-only agent can access a local Premiere session.

For landscape episodes, use the configured workspace's docs/LONGFORM.md and app.py longform commands separately from reel assembly. Confirm the saved revision, sequence, export range and permitted changes. Review competing source matches and chapter titles manually. For tags only, generate the two PNGs and leave audio, intro, gaps, timeline and end card untouched. Never write a Premiere project with these tools.

## Workflow

1. **Identify the edit.** Confirm the exact requested project, sequence, marked ranges, media paths, destination and authorization. Confirm dimensions and frame rate (1080 × 1920, 30000/1001), track states, media availability, trims, locks, muted audio and existing graphics. Use a fresh snapshot for live work; never reuse earlier-day IDs.
2. **Plan independently of live writes.** From the verified local repository root, read `AGENTS.md`, `docs/WORKFLOW.md`, and `docs/MERGED-REELS.md` if working with a pre-switched interview. Use the repository virtual environment. Review `app.py planner` output against intended reel boundaries; preserve source audio, cuts, effects, gaps and links. Use `profile.local.json` for buyer-specific settings, not the versioned sample. A supplied snapshot can be reviewed without Premiere.
3. **Transcribe and convert accurately.** With the buyer's existing local transcription dependencies, run `transcribe.py` against matching original source recordings or use a supplied source-timed transcript. Map word midpoints through clip in/out points. Listen to uncertain names, repeated phrases and code-switching; review every REVIEW token and retain the source word IDs. Do not invent spoken words. Check titles against the audio.
4. **Render and validate locally.** Run `app.py dry`, `preview`, `run` and `validate --job JOBID` as described in the workflow. Check the output manifest, captions, XML, transparent graphics and timing. Leave generated media in its job folder while referenced. The offline job renders graphics/XML, not a finished MP4.
5. **Guard Premiere changes.** Only when the buyer explicitly requests editing and supplies an unambiguous target, work on a fresh saved review copy. Inspect host and baseline, compare IDs, and run `native`, `stage`, and `assemble` against that exact copy. Never overwrite the original, unlock tracks or force failed writes. After timeout, reconcile actual clips and bins before retrying.
6. **Covers and delivery.** Follow `docs/DELIVERY.md`: use a distinct first-frame source still from each reel, preserve original facial pixels, face identity and expression; composite typography separately. Confirm approved title and part number and exactly two visible opening frames. Export each reel separately only on request. Verify each MP4 using `verify_export.py` with expected frame count, then inspect sync and editorial quality. Report paths, checks and unresolved issues.

## Safety, access and example

- Work on the buyer's own authorized media and project copy. Keep media, transcripts, credentials, model weights, local profiles and bridge logs private. The included synthetic example contains no buyer footage.
- No RAZ-hosted account, secret, API key, paid Agensi tool or external upload is required. Model downloads and package installation are separate buyer-approved setup tasks; live workflows communicate with the buyer's local Premiere bridge.
- Before processing real footage, a buyer with the configured local Windows workspace can run the included `smoke_test.py` using that workspace's Python interpreter. It uses six synthetic words across two reels, checks six caption graphics and validates the offline XML/media; it does not connect to Premiere or download a model.
- Example request: "Plan the marked portrait podcast reels, prepare Roman Urdu highlights, flag uncertain words and show the review before writing to a new Premiere copy."

For a local package or reference file whose content is missing, do not substitute fabricated files. Explain the missing requirement and keep the scope to planning until the buyer supplies the intended workspace or data.
