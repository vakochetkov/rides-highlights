# Local batch previews · June 19–21 trial

This is the reusable fast path, not the earlier July-specific blind benchmark. On the configured PC drop files on `Preview rides.cmd`, or run `.vision/Scripts/python.exe ride_batch.py <file1> <file2> ...`. The local Python environment, FFmpeg/FFprobe, CLIP tokenizer and ONNX weights, and YOLOX weights must already exist. No agent, remote model or external media service runs. Each output is independent. No concatenation across days.

- `rides/Review.html` lets you switch source, vote with K/X, step with N, trim with I/O and save/restore votes. The kept CSV is for **one original recording at a time**. `rides/<source filename>/Highlights.mp4` is the quick preview, `Suggestions.csv` all its original-time cuts. No overlays. `--page-only` rebuilds the catalog from completed reports.
- Automatic count is roughly one proposal per ten minutes of source, capped at 40 per recording. Use `--count 30` for a different maximum per file. Separate opening and closing handles, 14-second interior shots, chronological order. Categories ending in `?` are hypotheses, not facts. This is an editable starting point.
- `batch_index.py` streams original HEVC keyframes at their decoded presentation timestamps to CLIP and YOLOX. It records exposure/sharpness and optionally reads the camera clock with the locally cached Novatek digit templates. `ride_batch.py` scores scenery, bends, forest, dirt, landmarks, bridges, riders, traffic and possible passes. It discourages duplicates and static views, spaces picks and avoids detected recording jumps. It does **not** rerun every slower tracking, VAD, Butterfly or GPX specialist. Four-second sampling can miss short events. Templates require this camera layout; unknown clocks fall back to vision.
- Default is video only. `--zone 3` requests an optional same-date GPX check for local UTC+3 sources. Uses the existing conservative cleaning, splits recording pauses and tests plausible device lag against stationary cues. Ambiguous alignment does not affect selection. Any accepted pairing is still estimated and only proposes extra acceleration candidates. No assumption that July timing holds for another day.
- Caches are per filename and checked against original path, size and modification time. Do not mix duplicate basenames or replace sources under an existing cache. Back up votes before changing parameters. Move the corresponding output folder aside before rebuilding with different models. The small `parts/` MP4s are required by the review page.

## Trial

Three 1920×1080 HEVC/AAC recordings, 9,010 keyframes, ~10 hours total. June 19 is the closest route match: the cleaned track approaches both Ryazan and Vladimir, but extends past the recording. This does not establish which city appears in an individual edit. No June track passed the timing confidence check; all three edits use video evidence only.

| June 2026 | Original | GB (decimal) | Frames | Index | Suggestions | Preview |
|---|---:|---:|---:|---:|---:|---:|
| 19 | 3:58:18 | 7.71 | 3,575 | 141 s | 24 | 5:28 |
| 20 | 2:04:50 | 4.06 | 1,873 | 91 s | 12 | 2:40 |
| 21 | 3:57:28 | 7.70 | 3,562 | 129 s | 24 | 5:28 |

Index times exclude selection and rendering. The initial batch overlapped some exports with indexing on the same PC. Per-file timings are in `report.json`. Originals, paths, GPS, previews and votes stay out of Git.
