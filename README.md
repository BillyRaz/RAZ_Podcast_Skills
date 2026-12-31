# RAZ Podcast Skills

Build portrait podcast reels from a Premiere edit. Map Urdu speech to timeline cuts, review Roman Urdu spelling, render highlighted captions and transparent B-roll, then check individual MP4 deliveries. The included Codex skill guides an agent through the same workflow.

**Start here** · [Download ZIP](https://github.com/BillyRaz/RAZ_Podcast_Skills/archive/refs/heads/main.zip) · [Production walkthrough](docs/WORKFLOW.md) · [Thumbnail and export guide](docs/DELIVERY.md) · [Codex instructions on GitHub](https://github.com/BillyRaz/RAZ_Podcast_Skills/blob/main/skills/raz-podcast/SKILL.md)

## Marketplace distribution

For Agensi, see the [marketplace skill](SKILL.md) and [submission guide](docs/AGENSI.md) for buyer requirements, permissions, listing copy, packaging and review. The Agensi review ZIP excludes the nested Codex skill. Use the full GitHub checkout or GitHub ZIP for the setup commands below, including `-InstallSkill`. No marketplace approval is implied.

## Landscape episodes and existing Windows setups

[Long-form tools](docs/LONGFORM.md) read saved sequences, match topic cuts to episode placements, format reviewed chapters, extend an isolated PCM16 music bed and render framed images or paired name tags. Run these offline commands separately from reel assembly. They never write Premiere projects.

If a Python 3.12 x64 virtual environment already has the [core packages](requirements.txt), point setup at its interpreter. This skips pip and the Python launcher. Use the same interpreter for later commands. The example matches the tested workstation layout. Adjust the path for your machine.

~~~powershell
$py = Join-Path $HOME "AI-Tools\.venv\Scripts\python.exe"
powershell.exe -NoProfile -ExecutionPolicy RemoteSigned -File .\setup.ps1 -ExistingPython $py -SmokeTest
& $py app.py longform --help
& $py app.py longform tags --help
~~~

The command applies RemoteSigned only to that PowerShell process. Review setup.ps1 before running. The smoke test uses synthetic data and Segoe UI Black Italic. The reference environment used Python 3.12.10, Pillow 13.0.0, NumPy 2.5.4 and OpenCV 5.1.0. For live work only, see [bridge setup](docs/WORKFLOW.md). The release includes no virtual environment, fonts, recordings or models.

## Try it without footage

Use Windows 10 or 11, [Python 3.12 x64](https://www.python.org/downloads/windows/) with the py launcher, PowerShell and Segoe UI Black Italic (seguibli.ttf). Extract the ZIP to a writable folder or clone it with [Git](https://git-scm.com/downloads/win). Run from the extracted repository root. ZIP users can skip the first two commands.

```powershell
git clone https://github.com/BillyRaz/RAZ_Podcast_Skills.git
cd RAZ_Podcast_Skills
.\setup.ps1
.\.venv\Scripts\python.exe smoke_test.py
```

Setup builds a project-local environment and runs a dry plan. The smoke test maps a synthetic six-word transcript across two reels, renders six caption clips, then checks XML and media hashes. Look for **Passed offline job** and open the matching folder under jobs. This demo requires neither Premiere nor a model.

To regenerate only the sample profile and example JSON, run tools/build_demo.py with a new destination such as jobs/demo-copy. The bundled samples already work without this step.

## Install the agent and speech tools

```powershell
.\setup.ps1 -InstallSkill -ASR
.\.venv\Scripts\python.exe transcribe.py --download
.\.venv\Scripts\python.exe app.py doctor
```

The two switches are independent. InstallSkill copies the skill and a local repository pointer to CODEX_HOME/skills/raz-podcast (default ~/.codex/skills/raz-podcast). Keep the checkout in place and restart Codex. If you move it, update studio-root.txt. To upgrade, pull the latest code, compare the installed SKILL.md with the repository version and preserve your custom instructions. Setup refuses to overwrite an existing skill.

Example request for the agent

> Use $raz-podcast to inspect the marked reels. Prepare Roman Urdu highlights, flag uncertain words, and show me the planned cuts before writing to a new review copy.

The ASR switch installs the speech libraries. The separate download command fetches [Whisper large-v3 turbo in CTranslate2 format](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo). Transcription defaults to local CPU inference. Use --model with an existing compatible folder to skip the download. No recordings are bundled or uploaded by these scripts.

## Components and downloads

| Task | Requirements |
| --- | --- |
| Offline captions | Python, Windows font and [core packages](requirements.txt) |
| Local transcription | [ASR packages](requirements-asr.txt) and model weights. CUDA is optional for transcribe.py |
| Motion overlays and MP4 checks | [FFmpeg and FFprobe](https://ffmpeg.org/download.html) available on PATH |
| Live Premiere work | Licensed [Premiere Pro](https://www.adobe.com/products/premiere.html), [Node.js](https://nodejs.org/), [Premiere MCP server and panel](https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP) |
| Optional vector artwork | [BillyRaz/Raz_Vector](https://github.com/BillyRaz/Raz_Vector). Follow its own installation guide. Leave RAZ_VECTOR unset to skip its diagnostic |

The production reference used Windows, Python 3.12, Premiere 23.2 and adobe-premiere-pro-mcp 1.3.0. The supported edit profile is 1080 × 1920 at 30000/1001 fps. Doctor reports optional tools too. A missing optional tool does not block the caption demo.

## What runs where

- app.py handles snapshots, planning, conversion, rendering, XML validation and guarded review assembly. Run it with --help for all actions.
- studio/config/roman_urdu_mapping.json contains the shared phrase and token rules. Keep client-specific changes in a local profile.
- transcribe.py prepares source timestamps. verify_export.py decodes an exported reel and writes an opening-frame contact sheet.
- Cover generation and final Premiere exports are agent-assisted steps in [Delivery](docs/DELIVERY.md). The offline render produces graphics XML, not a finished MP4.

Do not commit jobs, local profiles, media, source transcripts or credentials. Retain each job folder while Premiere references its files. See [AGENTS.md](AGENTS.md) before modifying the pipeline.

## Pre-switched interviews

Before caption assembly, follow [the merged recording workflow](docs/MERGED-REELS.md) for speaker crops, continuous audio, graphics and two-frame covers. Run studio/merged_reels.py from the repository root.
