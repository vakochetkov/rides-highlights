# RideHighlights — local motorcycle footage selection

Find candidate moments in long helmet-camera recordings, inspect them in an offline HTML player and export original-time cuts. **Start with [the project snapshot](docs/README.md)** for the current results, limitations, local review paths and next steps. See [LosslessCut, local AI and paid inference](docs/losslesscut-and-inference.md) for the simplest editing workflow and a costed comparison.

This is an assisted editing prototype, not a finished automatic movie generator. GitHub tracks code, templates, tests and documentation. Footage, models, GPS data, generated reviews and personal choices stay local. The deep workflow currently depends on the configured Windows machine and specific recordings.

Working folder: `D:\External\B_ContentArchive\RideHighlights`. On this external volume Git cannot verify ownership. Run Git from this folder with `git -c safe.directory=D:/External/B_ContentArchive/RideHighlights status` rather than disabling that check globally.

## Current review · action, continuity and sound

Open **`action/Review.html`** for the chronological revision. Enable **★ Changes only** to jump directly to additions and recuts on June 17, 19 or 21. Open **`action/Sound.html`** for 14 peak-limited listening examples from the original audio. The earlier diary and marking exercise remain separate. [Review notes, source-coverage check and limitations](docs/action.md).

## Earlier chronological diary and short marking test

On the configured PC, open **`story/Mark.html` first** to mark a single 8:13 excerpt without seeing suggestions. Press **M** for each moment worth including; save the JSON. Then open **`story/Review.html`** for all five June days. It combines both earlier lists in source order, including the hotel approach and newly inspected closing scenes. The older reviews remain independent. [Diary workflow, selection limits and rebuild](docs/diary.md).

## Missed moments · supplemental review

Open **`recovery/Review.html`** for additions outside the June 17–21 deep shortlists. June 17–18 use visual evidence, camera motion and locally reviewed markers. June 19–21 use the cleaned estimated GPX alignments to find longer winding sections, changes in altitude and rolling acceleration as well as low-speed departures. The original edits and votes are separate. [What was missed, how to reproduce the searches, and Resolve handoff](notes/recovery.md).

## June 17–18 · approach to Ryazan

Open **`approach/Review.html`** for the earlier two days and **`approach/Usage.html`** for the measured resource snapshot. `trip/Review.html` stays separate so its earlier votes remain valid. The two reviews link to each other. Each finished day has a **Timeline XML · FCP 7** option for an editable rough cut linked to the camera original. [Processing, usage and XML handoff](notes/approach.md).

## June 19–21 · quality-first review

On the configured PC open **`trip/Review.html`**. Choose a day and start with **Shortlist**. Select an alternative under the player to compare timings on the same stretch, or use **±30 s context**. **Extended** is a broader pool; **All discoveries** keeps the specialist alternatives. **First pass** brings back the previous fast selections. Votes, trims and CSV exports refer to the original source time, not the preview or reel.

[How the three-day deep pass works, evidence checks, local rebuild and limits](notes/trip-review.md). This quality pass is separate from the quicker drag-and-drop launcher below.

## Fast previews · more dashcam recordings

On the configured Windows PC, **drop one or more full-day MP4/MKV files on `Preview rides.cmd`**. Double-click the launcher without files to reopen the last review. No chat, inference API, server or uploads. Each source gets a separate chronological reel and original-time LosslessCut CSV in `rides/<original filename>/`. `rides/Review.html` switches recordings without mixing timestamps or votes. Keep the entire folder together.

For optional GPX screening in local UTC+3 time, run from the project root in PowerShell:

```powershell
$rides = Get-ChildItem ..\novatek\Movie\202606*.mp4 | Where-Object Name -Match '^202606(19|20|21)_'
.\.vision\Scripts\python.exe -X utf8 ride_batch.py --zone 3 @($rides.FullName)
```

[Batch usage, limitations and June trial](notes/batch-preview.md). This fast path uses local visual, vehicle and rider evidence, not all the comparison tools. The earlier July tests remain independent.

## July 31 · one road at a time

Open `blind/Compare.html` locally. Each of four tests shows one continuous 90-second recording and up to seven anonymous 12-second selections. Press **Uncut 90 s**, then any **Pick**. The player seeks inside the same file, never switches roads automatically, and shows the original time and the selected interval. Optional: mark your own choice first. Keep/Skip are independent and toggleable. Save votes, export kept ranges for the full-day MP4, then reveal the method names. The numbered IDs stay fixed for all four tests and reloads. They are not the previous A–G codes.

[Source audit and short-window test protocol](notes/blind-roads.md). Earlier compilation reels below remain available for editing, **not** as the blind comparison.

## July 31 specialist review

- Open `discovery/Review.html`. It starts on 24 additional candidates (eight scenic turns, eight possible passes, eight possible rider interactions). **Near a pull** puts five nearby finds alongside the seven acceleration clips. Use K/X/N and I/O to vote and trim. Export the kept ranges as a LosslessCut CSV for the original video. Votes from earlier pages are separate.
- `discovery/Discoveries.mp4` (7:28) is the new full-day supplement. `discovery/Original three.mp4` (4:46) merges the previous three comparison reels; `discovery/Joined hour.mp4` (10:05) merges all seven methods on that same hour. Each has a matching full-day CSV. No GPX widgets, maps or speech claims.
- [Specialist trials, timing caveats, dependencies and exact rebuild steps](notes/specialists.md). A–G labels are stable going forward. The original A–C order changed on every load and was not recorded.

## July 31 · riding-hour comparison and acceleration review

- `hour/Compare.html` — blind comparison of RideHighlights with **two actual Butterfly runs** on the same hour of mostly moving footage. No GPS was supplied to any of these three selectors. Click the numbered shots, mark keepers and save each desired CSV before reloading. [Method, timings and alternatives](notes/riding-hour.md).
- `launches/Review.html` — seven separate low-speed acceleration suggestions across the whole day. The map and telemetry UI were retired. GPX is for cleaning, synchronization and finding events only. `launches/Rolling pulls.mp4` is a plain video reel and `launches/Rolling pulls.csv` imports against the original. No claim of timed zero-to-100 performance. Not added automatically to earlier proposals.

## July 31 · cumulative review and initial equal-input test

- Open `library/Review.html` for all rounds together. 83 proposals become **70 non-overlapping ranges, 14:40** after merging touching/overlapping ranges without losing any part of an earlier pick. `library/Full selection.mp4` is the watch-through. `library/All rides.csv` is the unfiltered list for the original July 31 MP4, not the reel. No other day is included.
- The touring filter has 30 ranges, including 5 Views, 5 Bends, 5 Nature, 6 Dirt, 3 Overpass, 4 church candidates and 2 other POIs. The page also links to the rider-confirmed `round3/Church approach.mp4` (44 s). Other church guesses are not confirmed. The `Only in round 1` filter shows 5 ranges that would disappear entirely if the first pass were dropped. `library/ranges.json` retains every original label, pass and time.
- K keep, X reject, N next, I/O trim. Save progress to JSON, restore from JSON, or export only kept ranges to LosslessCut CSV. Existing votes in the three older pages stay there, not imported or overwritten. Regenerate with `python library.py` or `python library.py --page-only` for UI-only edits.
- Open `comparison/Compare.html` for a randomized A/B test using **one continuous 180 s input**. Watch first, then reveal titles, timestamps and the link to the unfiltered Dive Clip result. [Protocol, outcome and GPS alignment](notes/equal-input.md).

## Earlier outputs

1. `dive-test/out/runs/run-20261216-235225/Dive Clip.mp4`: unfiltered Dive Clip highlights from five 12 s excerpts (opening, earlier traffic candidate, midpoint, earlier stop candidate, closing). These are a smoke test, **not** a full-day scan or a representative quality benchmark. `Dive Clip.csv` maps back to the original.
2. `round2/Review.html`: 42 custom CLIP proposals from the full ride. K keep, X reject, N next, I/O trim. Export before closing. `round2/First pass.mp4` plays all 42 in chronological order. Open the original `20260731_140519_210825.h265.mp4` with LosslessCut for CSV import. The July 31 source and review UI are fixed for this experiment.
3. `trial/Review.html`: original 18, unchanged. [Archived initial test](notes/first-trial.md).

Round 2 uses the cached DirectML index, **not** Qwen. Opening and closing are the first and last 12 seconds, not necessarily the exact departure or arrival. Five restart guesses use a change in similarity of successive frames plus a visual query. Passing a vehicle and riding under a bridge have separate queries. Quotas guarantee suggestions, not accurate event labels. The pre-screen gate in the browser is not a VLM result. Check for false positives, especially static footage and bends. Mark a few missed events by source time before changing models again.

## Round 3 · 2026-12-17 · missed moments

`round3/Review.html` and `round3/Touring extras.mp4` (4:36) contain **23 additional RideHighlights suggestions**. They do not replace or overlap the earlier 42. Neither full-day reel is Dive Clip; the two upstream tests are separate. The earlier reel keeps its bridges/overpasses. All 65 ranges together total 13 minutes before selection.

- Traffic: [OpenCV Zoo YOLOX](https://huggingface.co/opencv/object_detection_yolox) on 4,258 full-width keyframes using ONNX Runtime DirectML, plus 6 fps sparse optical flow around 80 selected 18 s windows. The latter fits scale separately from translation and roll. Low expansion followed by a rise near detected traffic lights suggests starts. Changes also reflect turns, nearby moving vehicles, camera tilt and road geometry; do not read these labels as measured acceleration, emergency braking or a confirmed pass. A large vehicle near the side of a frame is not a clearance measurement. Short incidents between samples may still be missed.
- Touring: full-width CLIP search plus a small local Ollama/Qwen cross-check for church candidates. The 44 s original-resolution `round3/Church approach.mp4` covers 02:09:06–02:09:50. Two frames here prompted church matches; check by eye before assuming it is the requested one. Other POIs are visual search candidates only.
- Rebuild using `.vision` for `traffic_index.py` then `road_events.py`, `.venv` for `check_landmarks.py` and `.vision` for `extras.py`. These scripts and their caches are for this specific source. Vision dependencies include opencv-python-headless and `models/yolox.onnx` (the `object_detection_yolox_2022nov.onnx` weights). All frames, weights and caches stay out of Git.
- Both review pages now offer optional **whole-bar CSV** timing: enter constant BPM, 4/4 meter. Shorten each kept range symmetrically to fit whole bars, carrying rounding across edits. Align the first cut to a downbeat in the editor. No music upload, beat detection or rendering. Use frame-accurate edits; keyframe-only trims can shift cuts. Ordinary CSV is unchanged. Tested at 113 BPM on both lists.
- The date/time overlay at lower right is promising for GPX synchronization without TS originals. Windows OCR read a date and partial time in a sample at 02:00:00, not reliable seconds. Require multiple consistent reads on each side of a timestamp jump before applying GPS. Correct horizon per shot before flattening the final timeline, not across a whole montage.

## Measured result · 2026-12-16

Dive Clip + Qwen used the RX 6700 XT over Vulkan (29/29 model layers on GPU). It took 214.2 s for 60 s of input: 15 coarse + 25 fine calls. Four fine responses were invalid JSON at a 256-token cap. All seven retained clips got the same 9/10 and 0.95 confidence, including one described as not a highlight. This is too slow and too weak at ranking to justify running across the day unchanged. Test a stronger model on a shortlist only if its picks look useful. Round 2: 42/42 12 s previews validated, 8:24 total. GPX: 10,255 points, 10,176 retained, 57 continuous runs; no assumed clock alignment.

## Repeat locally in PowerShell

Use the checked-out [Dive Clip v0.36.0](https://github.com/tiwu/dive-clip-tui/tree/97f60a18ccd0ed6a605f053c5f3bf63a6e059509) unmodified. We use its CLI scan, not its interactive terminal UI. `dive_trial.py` starts portable Ollama 0.40.22 (CPU/Vulkan build files, no CUDA) on loopback 11437, cloud disabled, Qwen3-VL 2B Instruct Q4_K_M. Model blobs verified against registry digests. No autostart. Logs under `runtime` and `dive-test`; `dive-test/local.yaml` is regenerated for each run. `dive_export.py` simply orders the tool's rendered clips and maps timestamps, without filtering or rescoring. Keep the same five excerpts in `dive-test/input` for comparison.

```powershell
.\.venv\Scripts\python.exe -X utf8 dive_trial.py
.\.venv\Scripts\python.exe dive_export.py
# Regenerate the separate full-day review using trial/index.npz:
.\.vision\Scripts\python.exe shortlist.py
.\.venv\Scripts\python.exe -X utf8 review.py
```

## Optional GPS — no automatic match from date alone

`python gpx_pair.py` inspects the July 31 track; `--video` and `--track` override. No unique same-day track: skip or specify one manually. Original GPX is read only. Check `telemetry/<video stem>/summary.json` and `clean-speeds.csv`. Reject invalid coordinates, times going backwards, isolated jumps and short fragments. Break at track boundaries, gaps over 15 s and impossible edges (`--max-kmh 250`). A stricter motion pass now breaks again at delayed fixes, static edges and velocity discontinuities before taking a five-sample local median of distance-derived speeds. Plausible noise can remain. These are not calibrated speed measurements.

The TS list has 71 source starts, including 7 intervals longer than 310 s. It is not a list of clip durations. The last timestamp in the merged filename is the last TS start. Never map the whole MP4 using one offset. For future merges save the actual cumulative video in/out times per TS along with the original local timestamps, timezone and one GPS sync cue.

For verified parts, create an ignored JSON file under `telemetry/` with `source` (exact MP4 filename), `track` (exact GPX filename), and `spans`: an array of `[video_start_seconds, video_end_seconds, "ISO start with zone", "ISO end with zone"]`. Match two observations within each continuous section; split across every recording pause. Run `python gpx_pair.py --anchors telemetry/anchors.json`. This writes `paired.csv` only for checked spans. It does not inject speeds into Dive Clip or change the review list. For all tests use `.vision/Scripts/python.exe -m unittest discover -s tests -v`.

## Horizon correction

Use an editor's rotation and crop on selected clips first (e.g. Shotcut Size, Position & Rotate). Calibrate on straight, level sections against vertical posts, not a banked corner. A fixed helmet offset and natural lean are different. For changing tilt use keyframes; compare against an uncorrected shot before batch processing. No rotation is baked into the index or review clips.
