# Offline workflow for a merged podcast

Run from the Studio root with Python 3.12. The planner reads JSON and creates a new file. It never opens Premiere.

    python studio/merged_reels.py private/shots.json jobs/plan.json

For a new normal-speed 1920 x 1080 recording in a 1080 x 1920 sequence at 30000/1001, pass a specification like this.

    {"anchorFrame":0,"gapFrames":539,"reels":[{"endSeconds":26.1,"shots":[
      {"sourceSeconds":10,"speaker":"guest","centerX":1500,"scale":182},
      {"sourceSeconds":18,"speaker":"host","centerX":460,"scale":184}
    ]}]}

Read the supplied brief in source time. Listen across each boundary. Keep complete answers and record adjusted times. Detect large frame changes on a low-resolution proxy at the actual source rate. Inspect the split screens to identify speaking turns even when the source does not cut. Use the previous edit as a reference for headroom and look room. Enter horizontal centers in source pixels. Scale is Premiere percent. The resulting x is normalized and vertical position is 0.5.

Use integer sequence frames with exclusive ends. On a disposable review copy retain earlier tracks and linked audio. Use identical video and audio trims per shot. Inspect the frame before and after every merged switch at the sequence display format. Move both trims together where conversion from 50 fps produces a one-frame flash. Recheck gaps, links, source paths and actual motion settings. Never reuse the old project IDs.

For captions extract each contiguous source run as mono PCM16 at 16 kHz. Align word times to the reel start, review missing speech and negations by ear, then run the Studio caption gates. Put short illustrative cutaways below captions in the graphics nest on V7. Place the matching Roman English portrait title over the first two frames on V8. Check frame three and the last spoken line. Export separately only on request.


## Razzaq layout and review

Use the scene crop only as a starting point. Mark solo, straight split and diagonal split shots separately. For each visible speaker measure centerX in the original 1920-wide frame. Multiply the coordinate from a 320-wide proxy by six. Start around 182 percent for solos and 186 for splits. Check headroom, leaning speakers and the diagonal seam. Add a speaker change inside a split without breaking audio. Keep existing camera layers assigned. Apply normalized x and y=0.5 to Motion on the review copy. Check both sides of camera changes at sequence rate.

Transcribe a continuous run per reel after locking its endpoints. Use that same source origin for captions and cap word ends at the exclusive reel end. Keep short contextual inserts on internal V3 below highlighted words. Use two per minute as a starting point and match each to speech. Count imported items by track, file, start and end before placing the nest once. Verify opening frames 1 through 3, an insert and the last line in Premiere. Keep the media folders with the review project.

Use the actual first-frame cover subject from each source reel. Preserve original facial pixels and expression. Composite typography separately over the source still. Do not regenerate, retouch or replace faces. Compare the cover against the source before placement.
