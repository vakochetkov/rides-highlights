# Riding hour and acceleration review · July 31 source

The rider flagged that the earlier three-minute test wasn't representative riding. Do not use that segment to judge performance on moving roads. Its measured Dive Clip scan (1,058 s per 180 s) implies about 5 h 53 min per hour **if the same fraction goes to fine scan**. No hour-long Dive run was performed.

## Comparison

`hour/Compare.html` compares 3 × 96 s reels in shuffled order. Play one at a time, mark keepers and download each CSV before closing. The original video for import is the full day. No music, added audio, stabilization, overlays or horizon corrections. Scores and labels aren't ground truth. Evaluate on usable shots, not score scales. This is a single hour, not a benchmark across bikes and routes.

- Continuous **video timeline** 03:30:00–04:30:00, not uninterrupted wall time. This includes a camera pause, stops and a mix of roads. The previous GPX estimate supports 3,160 s in continuous sample runs, with 2,965 s (49:25) between consecutive fixes both above 45 km/h. We chose the hour for riding coverage, not for individual selector hits. The inputs have no embedded telemetry and no selector saw the GPS or previous picks.
- Single shared 960×540 H.264, 15 fps, mono AAC proxy. FFmpeg generation took about 3:26 once (17.5×); SHA-256, source and offset in `hour/source.json`. Each selection run verified the hash separately before its timer started. Windows, Xeon E5-2690 v4, RX 6700 XT. Sequential fresh analysis wall times, not including common proxy creation, file hashing, setup, or export. Native settings differ intentionally; not an isolated model speed test.

| Method | Selection | Raw cuts | Common render | Matched shots with median estimated GPS >45 km/h |
|---|---:|---:|---:|---:|
| RideHighlights visual pass | 31.07 s | 12 | 6.83 s | 3/8 (4 unknown, 1 slower) |
| Butterfly classic, upstream CLI | 147.96 s | 8 | 6.93 s | 5/8 (3 unknown) |
| Butterfly bike with local DirectML adapter | 178.96 s | 8 | 5.84 s | 8/8 |

RideHighlights used fresh full-width 1 Hz CLIP with the road prompts, label and image diversity penalties and 55 s minimum separation. This measures the visual selector, not the entire multi-stage YOLOX, GPS and flow pipeline. All three were asked for 12 × 12 s. Upstream `CANDIDATES_PER_CLIP=8` limits a single input to eight, even when there is plenty of footage. For the matched edit only, `review_reels.py` retains the eight highest scoring cuts per method, then orders them by time. Raw JSONs and CSVs remain. The displayed comparison uses `* matched.csv`. The classic CLI rounds the printed timestamps to tenths of a second.

[Butterfly](https://github.com/liambarrett26/butterfly/tree/b1ed5e25ed3a5597052b14a324d650e0716eb2d0) used the upstream bike preset, 6 Hz Farnebäck flow, 2 Hz image metrics, audio peaks and upstream quality gates. The first run is the stock `--no-clip` path; not all bike preset features affect video with no GoPro telemetry. The second runs upstream analysis and selection with an injected local ONNX CLIP scorer on 7,200 fresh 2 Hz frames. It uses the bike prompts and upstream semantic, aesthetic and negative-prompt formulas. Center crop with OpenCV resizing, ViT-B/32 ONNX weights and a scale of 100 replace the default OpenCLIP LAION checkpoint and PyTorch preprocessing. **Not** a test of their default model. No changes to their checkout. No weights or footage uploaded.

The DirectML Butterfly cut shares **1.7 s** with the matched RideHighlights cut; the classic selection shares no time with either. This is evidence for complementary proposals, not proof of editorial quality. Unknown speed is not evidence of being stopped. None of the matched edits spans a complete low-speed-to-100 pull. A single point of high speed is not a launch. The next comparison should judge visual quality and variety, and whether to use a riding preference plus a separate, capped stop category. Never veto untracked scenic or landmark clips just because GPX is absent.

## Acceleration and GPS

`launches/Review.html` has seven independent clips (3:25 total), with click-to-play, optional auto-next and a switchable GPS layer. `Rolling pulls.mp4` is clean. Five have a low point below 40 km/h followed by two consecutive cleaned estimates at least 100 km/h. Two reach at least 90 km/h. Only the fifth overlaps an earlier cumulative range. These are suggestions, not timed runs or confirmed stationary starts.

`launches.py` requires a local low, at least six samples, a sustained increase of at least 52 km/h within 21 s, no large reversal on the way to the target, and one uninterrupted GPX run without a video-time delta over 3.1 s. Keep handles before/after, and an extended video lead-in before two tracks resume. Test clips 3 (03:51:33.467, first supported estimate ~18 km/h) and 4 (04:01:13.467) for the actual departure. The graph shows unknown, not zero, during gaps; no stopwatch, interpolated route through pauses or claim of sync accuracy. The lowest cleaned median speed in the paired data is 13 km/h. A genuine stationary start needs independent verification (e.g. stable ground features before launch and rising engine note). Keep original anchors and unfiltered GPX for later verification.

`launch_review.py` converts only the supported part of each preview into relative east/north metres (north up); no road tiles, web API, absolute coordinates or permanent graphics. The trace is still private location-derived data; keep it local. Next: verify sync against a few known transitions, make data availability explicit for old suggestions, use route curvature and acceleration as additional independent shortlists, and render an optional removable overlay on selected shots only. For public export hide identifying endpoints and location details. Keep the original master clean.

## Reproduce

Use the existing `.vision` environment and July 31 clock/GPX outputs from [the previous trial](equal-input.md). Isolated upstream checkout `runtime/butterfly`, detached or checked out at the commit above. Create `runtime/butterfly-env` with the same Python 3.14 base. Install the upstream base dependencies there: `telemetrik==0.1.0 numpy==2.5.4 scipy==1.18.1 matplotlib==3.11.2 opencv-python-headless==4.14.0.94 pillow==12.3.0`. No PyTorch required for this comparison. The adapter appends `.vision/Lib/site-packages` for the local ONNX runtime and tokenizer. Run from project root in PowerShell:

```powershell
.\.vision\Scripts\python.exe hour_trial.py ours
.\.vision\Scripts\python.exe hour_trial.py butterfly
.\runtime\butterfly-env\Scripts\python.exe -X utf8 butterfly_dml.py
.\.vision\Scripts\python.exe launches.py
.\.vision\Scripts\python.exe launch_review.py
.\.vision\Scripts\python.exe review_reels.py
.\.vision\Scripts\python.exe -m unittest discover -s tests -v
```

Input, upstream checkout, local dependencies, caches, timing data, GPS data and outputs are not tracked in Git. Use a new trial directory to preserve existing output when changing inputs.

## Other contenders

- [AI-autoedit](https://github.com/pawkor/ai-autoedit) is the next direct motorcycle competitor: visual scoring, interactive thresholds, manual overrides and GPS speed/turn scoring for Insta360. Evaluate the selector separately from CUDA/NVENC and its camera-specific GPS path on this AMD PC. Do not assume it consumes these external GPX files directly.
- [Ride Storyteller](https://github.com/TKMT-ish/ride-storyteller) is the most relevant alternative for GPX evidence, gaps and route chapters. Try offline event generation before judging a full film; its documented Gemini stage is outside the local-only test.
- [Ride Recap](https://github.com/ianmacomber/ride-recap) has a local VLM option, deduplication and a good must-include idea. Its FIT and bicycle training metrics are a worse match for this input. [VideoBrowser](https://github.com/tn8or/videobrowser) is better for nearby riders and track telemetry. [GoPro highlight pipeline](https://github.com/sandovalchristian033/gopro-highlight-pipeline) depends on unavailable embedded gyro/accelerometer data. [mpv-camera-triage](https://github.com/aminkevich/mpv-camera-triage) is useful for marking misses and training feedback, not automatic discovery.
