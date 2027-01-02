# RideHighlights project snapshot

Current review: [action, continuity and audio](action.md). Prior [chronological diary and short manual exercise](diary.md). Earlier recovery baseline: [fdbf5a4](https://github.com/vakochetkov/rides-highlights/commit/fdbf5a4) on `develop`. [Repository guide](../README.md) · [LosslessCut workflow and inference costs](losslesscut-and-inference.md)

**Current recommendation:** use the local detectors to find possible events, review them against continuous footage, then take the kept CSV into LosslessCut. Use a timeline editor only for shots needing more than cuts. [Filmora automation](losslesscut-and-inference.md#filmora-as-an-optional-finishing-editor) is unverified on the installed version. The rider tried Pegasus and judged the results similar, not worth the cost. Prioritize local selection.

The goal is a **10–15 minute editable selection from a 4–8 hour ride**, not just a reel of distinctive frames. Look for complete maneuvers, winding roads, scenic changes, overtakes, rider encounters, meaningful stops, departures and arrivals. The system can reduce the amount to inspect. It has not demonstrated reliable automatic coverage of all those events.

## Where to start on the configured PC

From `D:\External\B_ContentArchive\RideHighlights`, open these files directly in a desktop browser. They are local files, not published web pages.

| File | Use |
|---|---|
| `action/Review.html` | Current five-day revision. Filter to **★ Changes only** for additions and corrections. |
| `action/Sound.html` | Listening copies and reference clips from June 17 and 21. |
| `story/Mark.html` | Original June 21 personal marking exercise. No automatic proposals are displayed. |
| `story/Review.html` | Main chronological diary: combined choices, additional scenes, per-day CSV/XML and sequential playback. |
| `recovery/Review.html` | Prior supplement only by default. Switch days; compare New picks with Earlier shortlist. |
| `approach/Review.html` | June 17–18 original deep selections, alternatives, extended pool and reels. |
| `trip/Review.html` | June 19–21 original deep selections, including estimated GPS evidence where available. |
| `discovery/Review.html` | July 31 cumulative specialist review. |
| `blind/Compare.html` | July 31 controlled comparison on four continuous roads, not a highlights reel. |
| `rides/Review.html` | Fast previews. The drag-and-drop `Preview rides.cmd` works for additional MP4/MKV files on this PC, **not** the full deep pipeline. |

Use **K** to keep, **X** to skip, **N** to advance and **I/O** to trim. Back up votes to JSON before moving files or regenerating pages. Review pages have independent state. A fresh clone does not contain the player media, weights, environments, source manifests, manual edits or votes.

## June 17–21: what was actually produced

Source intervals are measured in each full-day original, not wall time. The following counts and durations come from the two sets of local `Shortlist.csv` files, not rendered reel lengths. The deep and supplementary shortlists were checked together for zero source-time overlap per day. Rounded durations may not add exactly.

| June | Source | Deep picks | Additional picks | Combined review time |
|---|---:|---:|---:|---:|
| 17 | 3:44:48 | 34 | 32 | 29:11 |
| 18 | 2:17:52 | 21 | 8 | 11:28 |
| 19 | 3:58:18 | 36 | 15 | 22:20 |
| 20 | 2:04:50 | 19 | 15 | 15:34 |
| 21 | 3:57:28 | 36 | 15 | 22:30 |
| **Total** | **16:03:16** | **146 · 53:21** | **85 · 47:42** | **231 · 1:41:03** |

These are **proposals, not approved edits**. This table counts only the two earlier passes. The [diary](diary.md) keeps all 231 source intervals and adds further choices, for 397 total. Extended pools include their own shortlists; do not add them again. Alternatives, context and manual trims can overlap. Review time here means playback of the proposed intervals once, not measured user effort.

### What failed and what changed

- The fast selections were not useful enough. The deeper edit still missed the substance of both June 17 fuel stops. One was buried in Extended; the other stopped at arrival. Long stretches of evening scenery and bends were underrepresented. Static-frame penalties and short individual peaks worked against the story.
- The supplement searches for pump and forecourt evidence over time, distinguishes a June 18 service bay from confirmed fueling, and adds sustained image motion and evening scenery. Some cuts were placed after local visual inspection. The June 17 search interval was ride-specific. Recovery on known examples is **not** a blind accuracy result.
- No timed GPX covering June 17–18 was found in the 48 files examined. For June 19–21, signed visual turns support provisional alignment to cleaned GPS on continuous spans. Route searches now cover 300/500/800 m stretches, linked turns, broad curves, smoothed elevation changes, departures and rolling acceleration. GPS gaps are never evidence of a stop. Optical expansion is not a speedometer.
- The July blind trial used seven methods on the same four 90-second roads. The methods often chose different worthwhile moments; near-duplicates were also common. This sample does not establish a winner. Unmarked choices are unknown, not rejections. Personal decisions are not part of this export.

## Implementation and evidence

| Stage | Current code | Notes |
|---|---|---|
| Index and quick preview | `batch_index.py`, `batch_gps.py`, `ride_batch.py` | [Batch workflow](../notes/batch-preview.md) |
| Deep visual pass | `trip_source.py`, `trip_vision.py`, `trip_details.py`, `trip_tracks.py`, `trip_check.py` | [June pipeline and validation](../notes/trip-review.md) |
| Camera clock and route | `clock_sync.py`, `gpx_pair.py`, `trip_sync.py`, `route_signals.py` | [Pairing and its limits](../notes/equal-input.md) |
| Rank, compare, export | `trip_rank.py`, `trip_report.py`, `trip_render.py`, `premiere.py` | [Handoff and resource accounting](../notes/approach.md) |
| Search for omissions separately | `recovery_motion.py`, `recovery_scan.py`, `recovery_review.py` | [Recovery, local rerun steps and limitations](../notes/recovery.md) |
| Earlier comparisons | `hour_trial.py`, `specialists.py`, `blind_trial.py` | [Riding hour](../notes/riding-hour.md) · [Specialists](../notes/specialists.md) · [Blind protocol](../notes/blind-roads.md) |

The configured machine runs Windows, a Xeon E5-2690 v4, 64 GB RAM and an RX 6700 XT with 12 GB VRAM. Local tools include FFmpeg, OpenCV, CLIP and YOLOX via ONNX Runtime/DirectML, Butterfly features, and Qwen3-VL 2B via Ollama/Vulkan. These have different jobs; Qwen does not select the entire ride by itself. Speech tests did not establish intelligible rider conversations.

**Resources:** June 17–18 deep processing took 1:09:30 elapsed and 6:36:52 CPU core-time. Sampled GPU compute plus 3D was about 32 min and codec time about 33 min; engines overlap. Generated data occupied 33.76 GB, largely continuous references. The supplementary review reused those videos. Its additional motion scan took 7:52; complete CPU/GPU counters were not recorded for that scan. These are different runs, not a general throughput guarantee.

**Validation:** run `.\.vision\Scripts\python.exe -m unittest discover -s tests` from the configured root. The baseline had 37 passing tests. Local checks covered bounded playback logic in a simulated browser, links, CSV timing, source overlap and XML frame alignment. Actual import into a particular editor and subjective edit quality require separate checks. The generated FCP 7 XML files link to the original; they are not native Resolve projects.

## Next decisions

1. The first manual comparison has been made. Validate the new cut boundaries on unseen examples. Compare cue points and explicit intervals separately, with no inference of negative votes. Do not overwrite old selections.
2. Make the event search reusable across arbitrary recordings. Separate stop and departure evidence from the strict moving-GPS filter. Group related phases while respecting recording gaps.
3. Add a local feedback importer that preserves unmarked choices and groups duplicate footage. Compare on a held-out ride with a fixed review-time budget before adjusting selector weights.
4. Test whether longer local scene context improves event discovery and cut boundaries before switching models. [Pegasus is not on the active plan](losslesscut-and-inference.md#paid-inference-decision). No paid endpoint, model subscription, editor plugin or cloud upload is required.
