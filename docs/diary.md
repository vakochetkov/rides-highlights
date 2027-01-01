# Chronological diary and manual exercise

The film should follow the journey from departure through arrival. Personal memories, views, encounters and bursts of energetic riding belong where they occurred, not in a separate action reel. The diary is a **selection pool**, not the final running time. About 100 proposals for a full recording day is acceptable. Quiet stretches do not need to contribute, and several shots may belong to the same event.

## Mark first, then compare

1. Open `story/Mark.html` locally before reviewing June 21. It references one continuous 492.6-second H.264 proxy at 15 fps. It does not display automatic suggestions or labels. No need to watch the entire day.
2. Press Play and tap **M** for moments that belong in the film. It records a point without stopping. No minimum; no need to hit the exact start. Optionally use **I** then **O** instead for an exact range. Arrow keys jump five seconds. Add an optional tag or note to identify a personal memory that a detector could not infer.
3. Click **Save marks · JSON** and keep `20260621-my-moments.json` in Downloads. No network request is made. The local backup is specific to this exercise, not a vote file for the diary. Do not commit it.

Times in the backup are seconds from the original recording, including the proxy offset. The window is within one OCR camera span. Four sampled proxy frames matched the source at the expected times with mean absolute grayscale differences below 1/255 after downscaling. A point is a cue, not a claim about ideal cut duration. Compare which moments each round covered and which it missed, allowing for reaction time. Only explicit ranges support start/end comparisons. Treat unmarked events as unknown. This window was chosen for variety, not random sampling, and the rider may have seen earlier edits. It cannot measure whole-trip performance or justify training on its own.

## Diary

Open `story/Review.html` in a desktop browser. Select a date, click a card, and enable **Play in order** to advance through the filtered cuts. **End** jumps to the final cut in that filter. Use the full Diary without filters to check arrivals. Nearby alternatives, context, K/X votes, I/O trims and JSON backup work as before. The diary has a separate storage key: earlier votes remain on their original pages. Back up before moving files. The two earlier pages, manifests, cuts and votes are not overwritten.

| June | Diary | Extended (includes diary) | Diary playback |
|---|---:|---:|---:|
| 17 | 94 | 160 | 39:03 |
| 18 | 53 | 92 | 19:56 |
| 19 | 99 | 162 | 42:02 |
| 20 | 52 | 84 | 22:49 |
| 21 | 99 | 151 | 40:50 |

- The default combines all 146 earlier deep picks and 85 supplemental picks with 21 locally inspected diary scenes and 145 more candidates from the wider pools. Nothing was selected using answers from the marking exercise. All 397 intervals are non-overlapping within each day, before alternative choices or new trims.
- The old supplement filtered the original June 17 arrival out of its default view. The original cut itself ended before the last scenes. The diary keeps the approach at 03:42:05 and adds parking, getting off the bike and the rider in view at 03:43:59. The new scenes were inspected manually, not discovered automatically. Additional inspected scenes on June 18–20 include preparations, roadside breaks and the courtyard.
- Anchors are protected. For remaining space, `story_review.py` ranks existing extended proposals by event type and supporting evidence families, penalizes repeated titles and suppresses overlaps. The target is a ceiling of roughly 25 per recorded hour, capped at 100, unless protected choices already exceed it. No new per-minute or per-hour quotas. The underlying catalogs do retain biases from earlier searches. On June 19 the resulting ten-minute bins range from zero to nine picks.
- Export **Kept CSV · this day** for the full-day source in LosslessCut. `story/<day>/Shortlist.csv`, `Extended.csv` and `Story.xml` are pre-vote exports. The XML is FCP 7 interchange, not a Filmora project. The [Filmora options](losslesscut-and-inference.md#filmora-as-an-optional-finishing-editor) remain optional and untested. No model, editor or bridge installation is needed to view these pages on the configured machine.

## Rebuild and checks

Run `.\.vision\Scripts\python.exe -X utf8 story_review.py` after the deep and recovery reviews exist. It reads the original manifests, OCR spans and existing proposals, and reuses the continuous proxies. Local `story/<day>/anchors.json` files contain `[start, end, title]` rows for additional source inspections. These are not personal votes or training examples. They remain local; a rebuild without them will not reproduce the inspected additions. The story tree adds about 1.59 MB, not another set of videos. Keep `trip`, `approach` and `recovery` beside it.

`.\.vision\Scripts\python.exe -m unittest discover -s tests` ran 40 tests on the configured system, including simulated marking and restore with Node. Local checks covered original shortlist inclusion, camera bounds, CSV and linked audio/video XML frame ranges, and simulated playback through the final cut. Desktop editor import and playback in the rider's browser still require a human check.
