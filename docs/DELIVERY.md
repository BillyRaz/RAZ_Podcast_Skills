# Covers and separate exports

## Prepare the art

Inspect the preceding covers on the live timeline. Match their framing, palette, lettering and series numbering. Use a frame from the correct reel. Seek in source seconds using clip in + timeline time - clip start for normal-speed footage. For retimed or nested clips use Premiere's frame export. Prefer a clear singing pose for recitations.

```powershell
ffmpeg -n -ss 12.4 -i private/source.mp4 -frames:v 1 private/pose.png
```

Supply the pose and an approved reference to your image editor. An example brief follows.

> Make one 9:16 cover. Preserve the speaker's likeness, outfit and microphone. Match the reference's gold arch and red title panel. Put the approved Urdu title in the upper third. Keep the face clear. Add a part number only for a continuing series.

Proofread Urdu manually. The ASCII restriction applies to captions, not cover lettering. Confirm any disagreement between the requested title and recorded words. Use Roman English filenames, for example Qasida Part 3.mp4 and Aamina Ka Laal Aaya.mp4.

## Place and export

1. Open a fresh saved review copy. Record its full path, sequence ID, original marks, track states and reel boundaries. Use the actual first picture frame and exclusive end of each reel. Do not use a combined In/Out spanning several reels.
2. Import the approved portrait assets into a dedicated bin and match by full path. Use a free video track above graphics, for example V8 above V7. Place the still over [start, start + 2) at the sequence rate. Trim the timeline instance, not the original media. Center and fill the canvas without stretching. Check edges and avoid ripple edits. Preserve the underlying sound and all gaps.
3. Compare against the snapshot. Only intended cover events should change. Save a new review. For each approved reel separately, select its range and export H.264 Match Source High Bitrate, vertical 1080 x 1920, 30000/1001 fps, AAC. Use one unique filename per reel in the requested Day folder. Check for existing files before queuing. Restore the previous marks after export.
4. Expected frames = exclusive end frame minus start frame. Run the following from the repo root with your own filename and count.

```powershell
.\.venv\Scripts\python.exe verify_export.py "private/Qasida Part 3.mp4" 1648
```

The verifier checks streams, rate, duration, frame count and full decode. Open jobs/Qasida Part 3/opening.png. Confirm cover, cover, then program. Also play the final phrase and review sync, captions, transitions and sound. A decode pass cannot judge editorial quality.

If Premiere starts on black, compare stored marks with frame ticks (8,475,667,200 ticks per frame at this rate). In the 23.2 workflow a seconds-based API rounded marks down to an audio sample. A 0.0001-second positive offset to both requested marks fixed those exports. Only use this after reproducing that rounding issue. Verify again and keep the original review marks. Never shift the actual edit to fix an encoder boundary.
