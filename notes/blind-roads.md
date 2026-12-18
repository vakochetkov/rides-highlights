# Blind comparison · one continuous road per test

The previous chronological unions were intended for preserving material. They interleaved methods, jumped over intervening roads and sometimes spanned recording pauses. They did not answer which part of **the same short stretch** each method would choose.

## Source audit

`blind_source.py --audit` checked `discovery/Discoveries.mp4` (24 cuts), `Original three.mp4` (22) and `Joined hour.mp4` (45). All three source CSVs were chronological. At each of the 91 cut midpoints the script downscaled the actual reel frame to 64×36 grayscale, excluded the bottom four rows and compared it to nearby frames from the July 31 full-day recording (± roughly half a second for frame/AAC rounding). The worst best-match mean absolute difference across those 91 checks was 1.50 on a 0–255 scale. This is a midpoint check, not a guarantee about every frame or exact boundaries.

## Four separate tests

The new `blind/Compare.html` is local, not hosted on GitHub. Open it with `road-1.mp4` through `road-4.mp4` beside it. No compiled highlights are used as input. The four references come directly from `20260731_140519_210825.h265.mp4`. Each is continuous, 90 s, 960×540 H.264 at 30 fps with original audio re-encoded to AAC. Source offset and SHA-256 per reference are in the ignored `blind/inputs.json`.

| Road | Original time |
|---|---|
| 1 | 03:31:00–03:32:30 |
| 2 | 04:09:00–04:10:30 |
| 3 | 04:12:00–04:13:30 |
| 4 | 04:25:00–04:26:30 |

These are deliberate riding examples, not a random sample of the day. We required a single continuous camera-clock span and one cleaned GPX run covering nearly the whole excerpt. All four have about 89 s between the first and last available fixes. There are no stitched-in shots, reordering, maps or tool-specific renders. Each play button seeks the same local MP4 inside a round. No automatic advance. The nominal 12-second ranges are aligned to source proxy frames; browser stop times are subject to playback scheduling. Votes export exact source-time endpoints independent of playback latency.

Each method gets **one independent choice per road**, or no choice if its detector finds nothing. These are fresh short-window results, not the best of the previous hour's eight selections. The previously documented [specialists](specialists.md) are used with the same caveats: Butterfly classic and adapted DML use upstream scoring on each excerpt. RideHighlights ranks a fresh full-width visual index. The AI-autoedit reference only uses its prompts and scoring rules over that visual index. Ride Storyteller and GoPro POV operate only on the corresponding time slice of the already-cleaned GPX. Smooth riding uses the new Butterfly features and corresponding GPS samples. GPS remains approximate. For point events, center the window on the highest score and clamp at the excerpt edges. Two methods can agree exactly; no synthetic replacement for ties or abstentions. This run has 27 of 28 available choices and one no-pick. Timing logs are not comparable benchmarks because models and features are reused.

## Voting and reproduction

1. Watch one uncut road. Optionally pause and mark the beginning of your own 12-second selection. Compare that road's picks in any order. An identical choice is identified on playback, not silently replaced. Keep and Skip toggle independently by method and road.
2. Numbering is randomly assigned **once** in `blind/codes.json`, not on page load. Keep it to preserve identity across page rebuilds. Save votes to a local JSON file. Vote restores require the same inputs, choices and code mapping. Reveal the key after rating. The key is hidden from normal use, not secured against reading the HTML. The new numbers do not identify the previously shuffled A–C order.
3. Kept CSV is for the full-day original. Overlapping keeps and personal marks are merged for editing, not for vote counts. Votes from old pages are untouched.
4. With the prior July caches and upstream checkouts installed, use `runtime/butterfly-env/Scripts/python.exe -X utf8 blind_trial.py` for source generation, scoring and UI. For a UI-only update run `.vision/Scripts/python.exe blind_trial.py --page-only`. `.vision/Scripts/python.exe blind_source.py --audit` independently checks the earlier reels. Use `.vision/Scripts/python.exe -m unittest discover -s tests -v` for tests. Generated media, votes, GPX and cache files are ignored by Git.
