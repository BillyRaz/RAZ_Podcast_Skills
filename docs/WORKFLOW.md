# From marked edit to review

Run commands at the repository root after setup. For landscape work, follow [the offline episode workflow](LONGFORM.md) instead of the live reel steps. If setup used -ExistingPython, use that same interpreter in place of .venv below.

```powershell
$python = ".\.venv\Scripts\python.exe"
& $python app.py doctor
```

## 1. Connect and snapshot

Install the server and its matching CEP panel following the [Premiere MCP project](https://github.com/hetpatel-11/Adobe_Premiere_Pro_MCP). The reference used npm install -g adobe-premiere-pro-mcp@1.3.0 and the panel in Premiere. Verify the server entry file under the npm global root. Set RAZ_MCP to the full dist/index.js path if it differs from the default under APPDATA/npm/node_modules. The panel and server must share PREMIERE_TEMP_DIR (default LOCALAPPDATA/Temp/premiere-mcp-bridge). Keep the bridge local.

In Premiere, save a disposable project copy under jobs/session01/Review.prproj. Use a new session directory each time. Open the copy and select the source sequence. Check media online, sequence dimensions, frame rate, track locks, channel selection, marks and any parked recordings.

```powershell
& $python app.py probe
& $python app.py snapshot
Copy-Item profile.json profile.local.json
```

Use the printed snapshot directory. Check host.json, settings.json and baseline.json. A clip gap greater than 150 ms on the selected audio track starts a new run. Compare the run boundaries to the intended selection. Short pauses or room tone may make the count misleading. Inspect multi-mic, nested, retimed and overlapping clips manually before using the normal-speed mapper. Never treat an entire sequence as one export by default.

## 2. Make a local profile

Keep the demo unchanged. In profile.local.json replace these fields with actual values.

| Key | Meaning |
| --- | --- |
| name | Unique review name |
| project | Absolute path to the active disposable .prproj inside jobs. Use forward slashes in JSON |
| baseline, sequence | Snapshot baseline.json path and its exact id |
| audio, runs | One-based dialogue track and run selection, e.g. 1 and "2-4". Native extraction requires contiguous runs |
| asr | Source-timed JSON such as private/asr.json |
| tracks | Distinct one-based graphics lanes present and clear in the source snapshot |
| layer | Empty video lane on the review for the graphics nest, e.g. 7 |
| anchorFrame | First selected run start in absolute sequence frames. Use planner output |
| skipCovered | Only runs needing exclusion of already covered caption midpoints. Inspect other overlaps separately |
| graphicsJob | Job ID from the final validated render, needed before stage and assemble |

```powershell
& $python app.py planner --profile profile.local.json
& $python transcribe.py "private/source.mp4" --language ur --out private/asr.json
& $python app.py convert --profile profile.local.json
```

Use the untrimmed recording matching the source filename and time origin. Pass multiple source paths in one call for distinct recordings. The first audio stream is used. Check the intended dialogue is audible. Duplicate filenames, inconsistent channel routing and proxy time offsets require reconciliation before mapping. For a GPU installation with compatible CUDA and cuDNN, try --device cuda. Use CPU if the runtime is unavailable.

## 3. Review words and artwork

Inspect jobs/JOBID/source.json and roman.json. Listen to names, code switching, repeated words and recitation. Preserve source_word_ids and timing. The conversion gate expects printable Latin ASCII for highlighted captions. Use dictionary for recurring tokens and edits for an individual output ID. Example profile fragment follows.

```json
{
  "dictionary": {"آمنہ": "AAMINA"},
  "edits": {"14": {"original": "لال", "text": "LAAL"}}
}
```

Replace the example ID and original with the exact pair from roman.json. Stale edits fail. Run convert again after changes. Resolve all REVIEW markers. Inspect short_words.json after planning for highlights too short to display. For an optional CUDA second pass see studio/listen.py. The reviewASR object needs model and cuda directories plus media or a mono PCM16 16 kHz wav path. review-asr writes a new ASR job. combine uses explicit source spans in passes and a new combined output path. Review the selections in studio/consensus.py before using it.

For B-roll add a cues path to the profile. Each cue lives inside one selected run. Use absolute source-sequence frames with an exclusive end and a transparent 1080 × 1920 RGBA PNG. Example file follows.

```json
[{"cue_id":"portrait01","run":2,"kind":"portrait","startFrame":350,"endFrame":410,"path":"private/portrait01.png"}]
```

Use a relevant, approved portrait or contextual image. Leave clean space for faces and lower captions. A photo cue can include "motion": [1.0,1.08,0.02,5] for start zoom, end zoom, vertical shift and fade frames. FFmpeg must be available. Vector artwork is optional and managed separately in [Raz_Vector](https://github.com/BillyRaz/Raz_Vector).

## 4. Render and check

```powershell
& $python app.py dry --profile profile.local.json
& $python app.py preview --profile profile.local.json
& $python app.py run --profile profile.local.json
& $python app.py validate --job JOBID
```

Substitute the alphanumeric job ID printed by run. Each invocation creates a separate job. Inspect graphics.xml, manifest.json, roman.srt and the rendered media. Leave the files in place. Use status, pause or resume with --job for interrupted renders with unchanged inputs. Start a fresh job after changing inputs.

## 5. Optional Premiere assembly

Only proceed on the verified, saved copy with an editing request. Set graphicsJob in the local profile to the validated job ID. Confirm the host and original sequence still match the baseline. The following actions write to the open copy.

```powershell
& $python app.py native --profile profile.local.json
& $python app.py stage --profile profile.local.json
& $python app.py assemble --profile profile.local.json
```

Native duplicates the source and extracts the contiguous selection. Stage imports and checks the graphics sequence. Assemble duplicates the extracted edit and nests the verified graphics on layer without audio. Compare trims, gaps, effects, audio links, muted tracks and opening frames with the source. Inspect the resulting review and save it under a new name in Premiere. Keep native.json and requests.jsonl with the session.

If the panel disconnects or a write times out, stop and check the actual sequences and bin. Never replay an uncertain import. Use reconcile with the same profile for a recorded assembly attempt. If native extraction failed partway, inspect the log and duplicate IDs first. Preserve the failed session and use a fresh copy for a restart. For final delivery follow [Covers and separate exports](DELIVERY.md).

