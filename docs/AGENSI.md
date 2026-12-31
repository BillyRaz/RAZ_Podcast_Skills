# RAZ Podcast Skills — Agensi submission guide

This guide is for the creator preparing the marketplace submission. The root [SKILL.md](../SKILL.md) is the marketplace entry point; the existing Codex skill under `skills/raz-podcast/` remains unchanged for GitHub users.

## Listing fields (ready to copy)

**Title:** RAZ Podcast Skills — Premiere Pro Reels & Roman Urdu Captions

**Short summary:** Prepare, review and verify vertical podcast clips on your Windows editing workstation, from source-timed Urdu/English speech to highlighted Roman Urdu captions, transparent visual inserts, two-frame covers and separate exports.

**Description:** A video-editing playbook and local Python toolkit for podcast editors who use Adobe Premiere Pro. It maps speech timings to marked edit runs, preserves editorial decisions, produces reviewable Roman Urdu caption highlights and transparent graphics XML, and guides guarded assembly and export verification. For landscape episodes it also prepares chapter candidates, paired name tags, framed images and PCM16 bed extensions offline. The offline demo uses synthetic data and works without Premiere or a transcription model. Full rendering requires an existing configured Windows/Python RAZ Podcast Skills workspace; live editing requires a licensed Premiere Pro installation and compatible local MCP bridge. It does not host videos, generate full finished videos without Premiere, or guarantee spelling/editorial accuracy. Human review remains essential.

**Requires (enter separately):**

- Windows 10 or 11 x64, writable local RAZ Podcast Skills workspace
- Python 3.12 x64 and PowerShell
- Segoe UI Black Italic Windows font (`seguibli.ttf`)
- Pillow, NumPy, OpenCV (versions declared in `requirements.txt`)
- For optional local transcription: faster-whisper, huggingface-hub and compatible local CTranslate2 Whisper model; GPU acceleration optional
- For optional motion overlays and export checks: FFmpeg and FFprobe
- For optional live timeline operations: licensed Adobe Premiere Pro, Node.js, a locally configured Adobe Premiere Pro MCP server and matching CEP panel
- Optional Raz_Vector artwork workflow, installed separately by the buyer if needed

**Needs access to:** The buyer's local working folder, supplied recordings, snapshots, profiles and authorized Premiere review copy. Local Premiere bridge only for requested live operations. No hosted RAZ service, account, API key or Agensi paid tool is required.

**Categories/tags:** Video editing; Podcast; Adobe Premiere Pro; Captions; Roman Urdu; Short-form video.

**Example prompt:** "Prepare a review plan for my marked portrait podcast reels. Map the source-timed transcript into Roman Urdu word highlights, flag uncertain words, and show the planned boundaries before touching my saved review copy."

## Marketplace delivery and permissions

Agensi delivers the skill and text references through MCP rather than as a persistent installer. Our production Python code depends on sibling modules, examples, mappings and a local Windows workspace. The submission therefore includes the complete reviewable source and requirements, but the workflow invokes only a buyer's existing configured local workspace with their authorization. The agent must not automatically clone the repo, install packages, launch a host, download model weights or recreate marketplace-delivered skill files on disk. Without that workspace it may prepare a planning checklist or review a supplied snapshot/transcript, but must not claim execution. This distinction should be kept visible in the listing and confirmed in Agensi's review. The separate optional Codex installation in the GitHub README is a local-user workflow, not an Agensi install step.

The production reference is Premiere 23.2 with adobe-premiere-pro-mcp 1.3.0; compatibility with all agents, Premiere versions, OSes and GPUs is not asserted. Keep the normal human-review and explicit write gates. Keep private client data and credentials out of the marketplace ZIP.

## Package the approved revision

From the repository root, on a clean committed revision, create a ZIP with one root SKILL.md and the documented source dependencies. This creator-only command uses Git's tracked files, not a working directory's private jobs or media. It excludes the nested Codex skill to avoid accidentally creating a two-skill marketplace pack.

```powershell
git archive --format=zip --output="../RAZ_Podcast_Skills_Agensi.zip" HEAD -- SKILL.md README.md AGENTS.md app.py requirements.txt requirements-asr.txt setup.ps1 smoke_test.py transcribe.py verify_export.py profile.json docs examples studio tools/longform tools/build_demo.py
```

The nested Codex skill and the `-InstallSkill` switch are for the separate GitHub checkout; the Agensi ZIP is a review/source package, not a local installation bundle. Do not package `.git`, `.venv`, model binaries, cached files, client media, project copies, job outputs, credentials, local profiles or logs. No fonts, Adobe binaries or models are distributed.

Before submission verify:

- One `SKILL.md` at ZIP root, valid YAML name/description and no additional skill descriptors.
- ZIP under 50 MB and at most 1,000 files; text/code only, no symlinks, path traversal, bundled binaries or dependencies.
- All local scripts, sample inputs and documentation are present; declared requirements match the source.
- Review the tracked source for credentials and personal data. Run the synthetic demo and smoke test on a configured Windows 10/11 workstation; no live Premiere connection or model download for this test.
- Document any test that could not run. Do not assert Agensi approval or live host testing from ZIP validation alone.

Official marketplace references: [Packaging](https://www.agensi.io/docs/packaging), [What you can sell](https://www.agensi.io/docs/what-you-can-sell), [Creator FAQ](https://www.agensi.io/docs/creator-faq).

Submit the verified archive for review at [Agensi](https://www.agensi.io/sell) when the creator chooses price and publication. Listing review, acceptance, payout onboarding, and any licensing decisions are separate from this documentation and package check.

### Documentation preparation check (2026-12-31)

The marketplace frontmatter and workflow reference paths were checked locally. The included six-word/two-reel source mapping, Roman conversion and a synthetic merged-reel continuity/two-frame-cover check passed on Python 3.12. The original smoke test did not run on the Linux review machine because the production engine imports Windows-only `msvcrt`; the required Windows caption font and live host were not tested there. See the Windows setup and synthetic checks in README.md for the current release. No production Python files, project media or runtime settings were changed.
