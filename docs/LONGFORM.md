# Landscape episode tools

Use a configured Windows checkout with the core requirements. Keep input and output files under ignored private/ or jobs/ directories. The commands below illustrate filenames. Use new destinations for every run. Saved projects are read only. No bridge or live edits are involved.

## Run the portable additions

Example PowerShell from the repository root. Substitute your own sequence names, tracks, timings, reviewed labels and font. Use a single saved project revision for both snapshots. All time arguments are seconds.

~~~powershell
$py = ".\.venv\Scripts\python.exe"
$font = Join-Path $env:WINDIR "Fonts\seguibli.ttf"
& $py -B tools/longform/test_delta.py $font
& $py app.py longform snapshot "review.prproj" "Topics" topics.json
& $py app.py longform snapshot "review.prproj" "Episode" episode.json
& $py app.py longform match topics.json episode.json A2 A2 120.0 candidates.json
& $py app.py longform chapters reviewed.json 3200 chapters.txt
& $py app.py longform extend bed.wav 52.98 5.10 -12 extended.wav
& $py app.py longform inset photo.png inset.png
& $py app.py longform tags $font "Host Name" "Podcaster" "Guest Name" "Pakistani Singer" tags
~~~

- **snapshot** reads gzip XML from saved Premiere projects. It lists direct clip placements, source references and source in points. It does not see unsaved edits. Check sequence names and track layout first. It assumes the first two track groups are video and audio.
- **match** maps each topic source in point to every matching episode placement on the specified tracks. The final argument before the filename is the export start on the episode timeline. A source reference is valid only in the same project revision. Prefer the same continuous dialogue mic. Review duplicate matches, especially highlights repeated in the intro. Check alternate mics for omissions. Speed changes, nested edits, muted or disabled items and independent imports require manual review. Do not treat every cut as a chapter.
- **chapters** takes a reviewed JSON array such as `[[0,"Highlights"],[145,"Guest introduction"],[450.96,"Streaming income"]]`. Listen at each candidate in the actual export, split reordered topics, then supply these rows in episode order. Use the exported duration. Output is plain UTF-8 text with timestamps and topic names only. Checks include zero start, three entries, ascending order, ten-second spacing and final duration. Subseconds round down.
- **extend** inserts a copy of the preceding passage, crossfades the join and ducks the inserted portion by the specified dB. It preserves the tail and channel count of PCM16 WAVs. Use only an isolated music stem you have permission to edit. Audition the loop, check the ending and reconnect only that bed on a review sequence. This does not perform loudness normalization or automatic beat matching.
- **inset** generates a transparent 1920 × 1080 gold frame containing the full source image. Scale and position the PNG on an overlay track. It does not detect faces.
- **tags** outputs two transparent 1920 × 1080 PNGs of equal plate dimensions. The left and right options refer to screen position. Check the camera layout and spelling. Overlay each once for the same duration on two empty tracks during the first stable split after the intro. Long names shrink within limits. Shorten text if the fit check fails.
