# July 31 · specialist comparison and missed moments

The rider preferred the combination of all three original selectors. The previous page shuffled labels on load without recording its order. We cannot attribute the old A/B/C feedback without a saved CSV or a timestamp. Both current pages use fixed labels. `discovery/Review.html` keeps votes and trims by source range and method, permits JSON backup/restore, and unions overlaps **after** trimming when exporting the kept CSV. It does not import old browser votes. No GPX overlays, maps or graphics: use a separate editor for telemetry if desired.

## The riding hour

Same 03:30:00–04:30:00 source interval and shared 960×540 15 fps proxy as [the previous test](riding-hour.md). Each method gets eight 12-second cuts. The original three were **not** rerun; they are unchanged selections. The new comparisons are complementary components, not seven complete editors or a cold-start speed ranking. All steps local, no media or track uploads.

| ID | Method and scope | Measured selection time | First source shot |
|---|---|---:|---|
| A | RideHighlights visual pass | 31.07 s | 03:32:53 |
| B | Butterfly bike classic CV | 147.96 s | 03:33:36 |
| C | Butterfly bike + local DirectML CLIP adapter | 178.96 s | 03:31:41 |
| D | Ride Storyteller `sharp_turns` on cleaned GPX | 0.36 s | 03:45:51 |
| E | GoPro highlight pipeline `pov` speed signals and segments on cleaned GPX | 0.29 s | 03:31:24 |
| F | AI-autoedit config and scoring reference, cached CLIP | 0.83 s | 03:31:57 |
| G | Custom smooth-riding selector using cached Butterfly features and cleaned GPS | 8.54 s | 03:30:28 |

D–G times include the actual component scoring, not proxy creation, file hashing, previous clock synchronization, cached feature computation or rendering. Input coverage is unequal: GPX can only cover supported portions of the hour. G also requires a Butterfly DML run and F requires the A image index. D and E use the GPS timeline, not video inference. D uses the upstream open-source turn finder only, **not** Gemini or its story generation. It found just four qualifying turns at 35°, so the declared touring profile lowers the default 90° threshold to 25° to include sweeping bends: 12 events before selecting eight, not necessarily the prettiest ones. E supplies the cleaned speed series in m/s through the upstream telemetry API, separately for each continuous intersection of GPS and camera spans. Its `gps_fix=2` enables the speed input, not a measured precision. No invented accelerometer or gyro data, no artificial zero speeds, no score interpolation across recording breaks. Native segment candidates and peak times are retained in `POV.json`. The speed score saturates for several sections; close scores are not a precise ranking. Quiet, DC-biased audio was excluded from E.

F uses upstream positive and negative prompt sets with our ViT-B/32 embeddings at three-second intervals, positive mean minus weighted negative mean, three-sample smoothing and peak suppression. This is **not an AI-autoedit run**: the full PyTorch scan, different weights and CUDA/NVENC export are out of scope. Its negatives penalize stops and city traffic, so it should not replace the interaction selector. G looks for continuous moving shots with low jitter, good sharpness and aesthetics. No frames were stabilized. GPX and cached metrics remain estimates, not hard truth.

`Original three.csv` merges 24 proposals to 22 ranges, 286.3 s. `Joined hour.csv` merges 56 proposals to 45 ranges, 604.4 s. Reel lengths can differ by tenths of a second from CSV duration after 15 fps frame rounding and AAC padding. The raw proposals remain available independently. All CSV times refer to the original day, not the proxy.

## Full-day supplement

- Re-scored 4,258 cached full-width images with local YOLOX including people and motorcycles. Ranked nearby-person/vehicle context and temporary flank occupancy with CLIP. Analyzed 81 shortlisted 12-second windows at 4 fps, including neighborhoods extending beyond the acceleration picks. A short same-class track must grow toward the right edge and leave the frame. This is a **passing hypothesis**, biased toward riding to the left of a vehicle on right-hand traffic roads. Camera pans, oncoming traffic or a neighboring lane can fool it. No estimates of physical clearance. Eight of 25 qualifying candidates selected.
- For rider interaction, require repeated person and motorcycle detections in the same frames, use helmet/gesture prompts, and retain 24 seconds of context. The bike may be the camera rider's own; gestures, conversations and identity are not verified. Eight of 16 qualifying candidates selected. The raw Silero VAD pass detected no >0.5 frames. A high-pass, low-pass and +44 dB gain diagnostic yielded just one 32 ms frame over 0.5 across the day, not a credible utterance. No transcriptions or inferred dialogue. Measured raw VAD time: 24.64 s for the hour; 115.98 s for the full source. Filtered full day: 218.44 s with other work running. `speech_scan.py` reads audio only and stores probabilities locally.
- Ride Storyteller at 30° found 93 full-day heading changes; 71 survived the speed/context gate. Scenery prompts across adjacent frames, visual negatives and spacing prioritize eight. GPS alone can mistake ordinary intersections for great roads. No GPX data means unknown, not a veto on the other searches.
- `Discoveries.mp4` contains eight per category and uses the original 1080p recording as the preview source. At least eight seconds per proposal must be new after subtracting the previous library, pulls, all comparison cuts and reserve. The 448 s supplement adds ~408.55 s of new timeline coverage. `Near a pull` includes extra windows centered within 60 s of a pull range, including 03:26:39 (possible pass), 03:51:12 and 04:00:16 (rider proximity). The 161 review items represent 70 earlier merged library ranges + seven pulls + 56 comparison proposals + four previously unmatched visual picks + 24 new candidates. `All suggestions.csv` is 127 unioned ranges, ~33:40; a candidate pool, not a final cut. `Review.html` supports K/X/N, I/O, backup and source-time CSV. To compare methods by taste, use separate votes, not the number of detections.

## Rebuild after the earlier July caches

The project does not vendor any upstream source. Use pinned checkouts under ignored `runtime/` (sparse directories in parentheses). The local calls use only these repositories' existing Python functions or config. No cloud clients or upload steps are invoked.

- `ride-storyteller`: [TKMT-ish/ride-storyteller](https://github.com/TKMT-ish/ride-storyteller/tree/40d92d5f3a44cd8a0b69df3f6aa1ae1a65ddccf4) (`app/contracts`, `app/gps`).
- `gopro-algo`: [sandovalchristian033/gopro-highlight-pipeline](https://github.com/sandovalchristian033/gopro-highlight-pipeline/tree/37de2cb64e8e986de9ef8b23db84b87b26c4c35f) (`pov`, root `config.toml`).
- `ai-autoedit`: [pawkor/ai-autoedit](https://github.com/pawkor/ai-autoedit/tree/991314720041d471d4c400babcf29766cc8eab20) (root `config.ini`; `src/clip_scan.py` for reference only).
- Optional [Silero VAD ONNX](https://github.com/snakers4/silero-vad/blob/446da2ad95fc90d67a3b12e12ea3f5410b9b3ec4/src/silero_vad/data/silero_vad.onnx) at `models/silero_vad.onnx`, checked by digest. Does not drive the visual shortlist.

Use `.vision/Scripts/python.exe` for each, from the repo root. This trial is intentionally tied to the July 31 camera file and earlier caches, not an arbitrary new ride.

1. `specialists.py`, then `union_review.py --render` (D–G, combined reels, reserve, source-time CSVs). This uses `hour/`, `telemetry/`, the unchanged library and original launch previews. Preserve outputs elsewhere before a rerun if comparing versions.
2. `encounters.py` (cached YOLOX and neighborhood scans), then `discoveries.py` (extra picks and reel). Optional `speech_scan.py` independently.
3. `union_review.py` builds the unified review and all-candidates CSV. `launch_review.py` and `review_reels.py --page-only` rebuild the map-free launch page and fixed A–C page. `-m unittest discover -s tests -v` runs the tests.
