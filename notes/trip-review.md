# June 19–21 · quality-first trip review

The fast June preset was not a satisfactory edit. This pass revisits the complete three days rather than rescoring only those 60 suggestions. The first review, source files and blind votes are untouched. It is a local, assisted edit, **not** a new blind accuracy benchmark.

## June results

| Day | Shortlist | No overlap with first pass | Extended, including shortlist | Dense windows | Scene checks |
|---|---:|---:|---:|---:|---:|
| June 19 | 36 · 13:25 | 32 | 137 · 48:16 | 312 | 118 |
| June 20 | 19 · 6:29 | 13 | 73 · 24:23 | 169 | 63 |
| June 21 | 36 · 13:28 | 30 | 137 · 47:56 | 312 | 125 |

The 91 shortlisted cuts occupy about 33:22 combined. 75 share no source time with any of the previous 60 suggestions. This is a coverage comparison, not a quality or preference score. The 347-cut extended set is about two hours long across the three days. A nominal opening or closing with a hand covering the lens can be displaced in the shortlist by a nearby departure or arrival; the literal bookends remain accessible.

## Reviewing the result

Open `trip/Review.html` in a desktop browser. Keep the `trip` subdirectories alongside it. Each day is independent. The timestamps, Shortlist, Extended and Kept CSVs are offsets in that day's **full original MP4**, never the reel. The 1080p link only appears for a validated render matching the current shortlist.

- **Shortlist**: chronological edit. **Extended**: broader non-overlapping pool including the shortlist. **All discoveries**: more leads, including overlapping and uncertain alternatives. **First pass**: earlier fast picks, unchanged. **New vs first pass** requires zero overlap with those old cuts. Filters apply to the active collection; choose All discoveries to see specialist-only results.
- Click a thumbnail or comparison bar to play a bounded cut. The baseline edit and competing choices are on the same road reference with source time shown, not spliced from unrelated locations. **Nearby** includes other choices within 45 seconds where the reference and camera span allow it. **Context** gives up to 30 seconds on either side, also bounded. Compare a short peak against the whole approach, turn or exit. Hide names retains the July blind numbering for methods 1–7; it does not remove selection bias.
- **K/X** toggles keep/skip on the active cut; **N** advances. **I/O** adjusts the active choice, including during context playback. Reset clears that choice. Votes are per source, method and original bounds. Kept CSV merges overlapping ranges for the selected day. Use **Back up all votes** before closing, moving the folder or rebuilding. Unmarked is unknown, not rejection. A vote on another review page never transfers automatically.

## What changed

1. `trip_source.py` checks filename, size and mtime against each fast-pass manifest. 61 sequential analysis tiles (ten-minute cores, 45-second guard bands) are made from original footage with 960×540, 15 fps H.264 and AAC. Decoded video frame counts are checked. Reference time maps back by adding the tile offset. The guards are not counted twice in the edit.
2. `trip_vision.py` computes fresh wide CLIP embeddings every second. Butterfly's bike-preset analysis computes 6 Hz optical flow, technical evidence and 2 Hz center-crop CLIP with the local DirectML adapter. The classic branch drops all embedding/CLIP fields before upstream scoring and selection. Both use the same decoded technical features. AI-autoedit is the existing prompt/formula reference, not its full application.
3. `trip_sync.py` reads the existing camera OCR, reconstructs continuous spans and cleans the same-day GPX. Signed horizontal optical motion at 6 Hz is checked against independent bend events in a ±90-second search. Two disjoint subsets must agree within five seconds of the common peak. Agreement and peak separation gates can return no match. June 19: 12/15 turn directions agreed; June 20: 10/10; June 21: 21/25. The inferred camera-to-UTC offsets differ across days (−10799, −10804, −10809 seconds). This is **estimated**, not a confirmed anchor. No July offset, speed across gaps or zero-speed assumption. No telemetry overlay or map.
4. Accepted cameras use the offline Ride Storyteller turn detector, GoPro POV speed component, smooth riding and sustained low-speed pull detectors. Flowing-road and scenic-turn searches also work without GPS. A lateral image shift can be a head turn. Acceleration is not a timed 0–100 result.
5. `trip_details.py` uses the existing full-width keyframe objects plus fresh between-keyframe semantic peaks to choose 12-second neighborhoods. At 4 Hz YOLOX looks for vehicles growing toward the right edge, close groups and riders. Local Qwen3-VL checks three frames for encounters and individual stills for landmarks. It sometimes misses legitimate passes or invents landmarks. A negative model answer cannot veto a high-speed expanding track on its own. Proximity does not imply conversation or known physical clearance.
6. `trip_rank.py` groups near-simultaneous evidence without chaining a whole ride into one cluster. Similar CLIP methods count as one family. Scoring favors sustained events and complementary evidence, limits visual repetition against the closest prior view, and retains separate original choices. Optional local `editor.json` notes record thumbnail-based priority changes and titles; they are not user votes or training data. This June edit includes such visual spot checks. Fully automatic reruns without those notes can differ. Thumbnails are not a substitute for reviewing the video.
7. `trip_report.py` builds the offline catalog and CSVs. `trip_render.py` renders directly from the original, rounds video cuts to 30 fps, checks frame counts and duration, then fully decodes each concatenated 1080p reel. No music, horizon correction, overlays or remote inference.

## Rebuild on the configured Windows machine

The experiment is pinned to the three June recordings in `trip_source.DAYS` and their existing `rides` indexes. The configured environments, upstream checkouts, weights, local GPX and cached camera templates are not included in Git. Allow ample working space for continuous review references and 1080p outputs. Do not run two pipelines on the same cache.

```powershell
.\.vision\Scripts\python.exe -X utf8 trip_run.py
.\.vision\Scripts\python.exe -X utf8 trip_render.py
.\.vision\Scripts\python.exe -X utf8 trip_report.py --page-only
.\.vision\Scripts\python.exe -m unittest discover -s tests
```

`trip_run.py` supervises source, vision, detail, GPS, local Qwen checks and incremental review generation. The initial trial ran the track and scene checks as parallel consumers of the same loopback model; the launcher uses one owner and runs both checks per tile. Stage logs go to `runtime/trip-run-*.log`. Completed stages are reusable, not automatically invalidated on scoring/model changes. Move the affected day cache aside before changing analysis settings; retain local notes and vote backups. For ranking or local editorial changes only, use `trip_report.py` without flags, rerender changed days and then refresh the page with `--page-only`.
